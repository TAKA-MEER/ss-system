"""盤の位置を探すノード（ROS 2 の配線）。

`locate_core` の命令を実行し、昇降機・カメラ・検出器の出来事を渡す。
撮った画像の検出と `assemble.lift` はこのノードで行う。
`use_fakes` が false のときは本物の道（昇降機は `HveLift`、カメラは `HveCamera`、
検出は `Detector`）を使う。本物のカメラの静止画は別スレッドで取り、検出して床に戻した
結果を出来事として積む（ノードの周期を止めない）。

詳細設計: `docs/plan/detailed/DetailedDesign-locate.md`、
`docs/plan/detailed/DetailedDesign-core.md` §5、`docs/plan/detailed/DetailedDesign-names.md` §3・§5。
"""
from __future__ import annotations

import dataclasses
import math
import threading
import time

import numpy as np
import rclpy
from rclpy.action import ActionServer, CancelResponse, GoalResponse
from rclpy.executors import MultiThreadedExecutor
from rclpy.node import Node
from rclpy.qos import DurabilityPolicy, HistoryPolicy, QoSProfile, ReliabilityPolicy

from ss_msgs.action import LocatePanels
from ss_msgs.msg import CleanupDone, LocatorStatus, LugPoint, PanelTop
from unique_identifier_msgs.msg import UUID

from . import assemble, geometry, scan_plan, shot_log
from .detector import Detector
from .fakes import FakeCamera, FakeDetector, FakeLift
from .hve_camera import HveCamera
from .hve_lift import HveLift
from .locate_core import (
    CameraPoint,
    CameraRelease,
    CameraState,
    Cancel,
    FrameDone,
    GoalRequest,
    LiftGoto,
    LiftRelease,
    LiftState,
    LocateCore,
    RequestFrame,
    SendCleanupDone,
    SendFeedback,
    SendResult,
    Tick,
)

INTERFACE_VERSION = "6"

ACTION_NAME = "/ss/locate/panels"
CLEANUP_TOPIC = "/ss/locate/cleanup_done"
STATUS_TOPIC = "/ss/locate/status"

# 材料（tests/fixtures/proto_9265d2d.json）の合成データの値。
# 本物の値は WP-CAL-01 で校正する（names.md §5）。
DEFAULT_CAMERA_K = [
    1082.4794514973958, 0.0, 640.0,
    0.0, 1082.4794514973958, 360.0,
    0.0, 0.0, 1.0,
]
DEFAULT_CAMERA_DIST = [-0.018133423603158887, 0.0, 0.0, 0.0, 0.0]

CLEANUP_QOS = QoSProfile(
    depth=10,
    history=HistoryPolicy.KEEP_LAST,
    reliability=ReliabilityPolicy.RELIABLE,
    durability=DurabilityPolicy.TRANSIENT_LOCAL,
)
STATUS_QOS = QoSProfile(
    depth=1,
    history=HistoryPolicy.KEEP_LAST,
    reliability=ReliabilityPolicy.RELIABLE,
    durability=DurabilityPolicy.TRANSIENT_LOCAL,
)


class LocatorNode(Node):
    """`/ss/locate/panels` のアクションと `/ss/locate/cleanup_done`・`/ss/locate/status` を持つ。"""

    def __init__(self, **kwargs):
        super().__init__("locator_node", **kwargs)

        self._declare_parameters()
        self._read_parameters()

        self._lock = threading.RLock()
        self._shutdown = False

        self._core = LocateCore(self._core_parameters())

        self._frame_count = 0
        self._shot_count = 0
        self._shot_log_warned = False
        if self.use_fakes:
            self._detector = FakeDetector(self.fake_fixture, scene=self.fake_scene)
        else:
            # 学習済みモデルを読む（無い・SHA-256 が合わなければここで止まる）
            self._detector = Detector(
                self.model_file,
                self.model_sha256,
                self.detect_imgsz,
                self.detect_conf,
            )
        self._lift = (
            HveLift(
                self.lift_host,
                cmd_period_ms=self.lift_cmd_period_ms,
                state_timeout_ms=self.lift_state_timeout_ms,
                link_grace_ms=self.link_grace_ms,
            )
            if (self.hve_lift or not self.use_fakes)
            else FakeLift()
        )
        if self.use_fakes:
            self._camera = FakeCamera(self.fake_fixture, scene=self.fake_scene)
        else:
            self._camera = HveCamera(
                self.camera_host,
                lift=self._lift,
                cmd_period_ms=self.camera_cmd_period_ms,
                state_timeout_ms=self.camera_state_timeout_ms,
                snapshot_min_interval_ms=self.snapshot_min_interval_ms,
                image_timeout_s=self.image_timeout_s,
                link_grace_ms=self.link_grace_ms,
            )
        self._last_lift = self._lift.advance(0.0)
        self._last_height_m = self._last_lift.height_m

        self._events = []
        self._results = {}
        self._result_events = {}
        self._result_returned_at = {}
        self._pending_cleanup = []

        self._active_goal_id = None
        self._active_goal_uuid = None
        self._active_handle = None
        self._last_reject_reason = ""
        self._accepted_stamp = None
        self._progress_accepted_at = None
        self._progress_shot = 0
        self._progress_retries = 0
        self._progress_last_yaw = None
        self._progress_last_pitch = None
        self._progress_aim_arrived = False
        self._progress_lift_arrived = False
        self._progress_aim_failed = False
        self._progress_frame_failures = 0

        self._last_tick = time.monotonic()
        self._last_published_phase = None
        self._status_published_this_tick = False

        self._cleanup_pub = self.create_publisher(CleanupDone, CLEANUP_TOPIC, CLEANUP_QOS)
        self._status_pub = self.create_publisher(LocatorStatus, STATUS_TOPIC, STATUS_QOS)

        # 受け付けの判定が昇降機・カメラの今の状態を見られるように、最初の状態を渡しておく
        with self._lock:
            self._events.append(self._last_lift)
            self._events.append(self._camera.state())
            self._drain(self._last_tick)

        self._action_server = ActionServer(
            self,
            LocatePanels,
            ACTION_NAME,
            self._execute,
            goal_callback=self._on_goal,
            handle_accepted_callback=self._on_accepted,
            cancel_callback=self._on_cancel,
        )

        self._timer = self.create_timer(self.status_period_s, self._on_timer)

    # ------------------------------------------------------------------ 設定
    def _declare_parameters(self):
        self.declare_parameter("model_file", "model/lug_v3_s.pt")
        self.declare_parameter(
            "model_sha256",
            "5a4689a9d49d549f61dddb1f2fb375583e2a98ca0333791776e6b140f4e83227",
        )
        self.declare_parameter("detect_imgsz", 1280)
        self.declare_parameter("detect_conf", 0.25)

        self.declare_parameter("max_distance_default_m", 5.0)
        self.declare_parameter("top_height_default_m", 2.35)
        self.declare_parameter("two_lug_spacing_min_m", 0.5)
        self.declare_parameter("two_lug_spacing_max_m", 0.8)
        self.declare_parameter("two_lug_depth_default_m", 0.86)
        self.declare_parameter("two_lug_depth_std_m", 0.046)
        self.declare_parameter("panel_depth_min_m", 0.70)
        self.declare_parameter("panel_depth_max_m", 1.02)
        self.declare_parameter("rect_width_max_m", 1.5)
        self.declare_parameter("rect_depth_max_m", 2.5)
        self.declare_parameter("back_to_back_gap_min_m", 0.05)
        self.declare_parameter("back_to_back_gap_max_m", 0.35)
        self.declare_parameter("lug_front_inset_m", 0.135)
        self.declare_parameter("lug_side_inset_m", 0.025)
        self.declare_parameter("merge_tol_m", 0.10)
        self.declare_parameter("back_to_back_angle_tol_deg", 10.0)
        self.declare_parameter("back_to_back_overlap_ratio", 0.5)
        self.declare_parameter("status_period_ms", 200)
        self.declare_parameter("cleanup_timeout_s", 30.0)
        self.declare_parameter("cleanup_margin_s", 10.0)
        self.declare_parameter("cleanup_limit_max_s", 200.0)

        self.declare_parameter("scan_camera_height_m", 3.10)
        self.declare_parameter("min_camera_height_m", 2.95)
        self.declare_parameter("scan_pitch_down_deg", 20.0)
        self.declare_parameter("scan_view_down_max_deg", 70.0)
        self.declare_parameter("scan_overlap_ratio", 0.1)
        self.declare_parameter("settle_s", 0.5)
        self.declare_parameter("image_timeout_s", 5.0)
        self.declare_parameter("aim_timeout_s", 60.0)

        self.declare_parameter("camera_mount_x_m", 0.0)
        self.declare_parameter("camera_mount_y_m", 0.0)
        self.declare_parameter("camera_forward_offset_m", 0.0)
        self.declare_parameter("camera_height_offset_m", 0.0)
        self.declare_parameter("camera_optical_offset_m", 0.0)
        self.declare_parameter("camera_pitch_offset_deg", 0.0)
        self.declare_parameter("camera_yaw_offset_deg", 0.0)
        self.declare_parameter("camera_roll_deg", 0.0)
        self.declare_parameter("camera_K", DEFAULT_CAMERA_K)
        self.declare_parameter("camera_dist", DEFAULT_CAMERA_DIST)

        self.declare_parameter("use_fakes", False)
        self.declare_parameter(
            "fake_fixture",
            "ss_ws/src/ss_locator/tests/fixtures/proto_9265d2d.json",
        )
        self.declare_parameter("fake_scene", 0)

        self.declare_parameter("hve_lift", False)
        self.declare_parameter("lift_host", "hve-lift.local")
        self.declare_parameter("lift_cmd_period_ms", 100)
        self.declare_parameter("lift_state_timeout_ms", 600)

        self.declare_parameter("camera_host", "")
        self.declare_parameter("camera_cmd_period_ms", 100)
        self.declare_parameter("camera_state_timeout_ms", 600)
        self.declare_parameter("snapshot_min_interval_ms", 200)

        self.declare_parameter("link_grace_ms", 0)
        self.declare_parameter("shot_log_dir", "")
        self.declare_parameter("shot_save_images", False)

    def _read_parameters(self):
        def value(name):
            return self.get_parameter(name).value

        self.model_file = str(value("model_file"))
        self.model_sha256 = str(value("model_sha256"))
        self.detect_imgsz = int(value("detect_imgsz"))
        self.detect_conf = float(value("detect_conf"))

        self.max_distance_default_m = float(value("max_distance_default_m"))
        self.top_height_default_m = float(value("top_height_default_m"))
        self.two_lug_spacing_min_m = float(value("two_lug_spacing_min_m"))
        self.two_lug_spacing_max_m = float(value("two_lug_spacing_max_m"))
        self.two_lug_depth_default_m = float(value("two_lug_depth_default_m"))
        self.two_lug_depth_std_m = float(value("two_lug_depth_std_m"))
        self.panel_depth_min_m = float(value("panel_depth_min_m"))
        self.panel_depth_max_m = float(value("panel_depth_max_m"))
        self.rect_width_max_m = float(value("rect_width_max_m"))
        self.rect_depth_max_m = float(value("rect_depth_max_m"))
        self.back_to_back_gap_min_m = float(value("back_to_back_gap_min_m"))
        self.back_to_back_gap_max_m = float(value("back_to_back_gap_max_m"))
        self.lug_front_inset_m = float(value("lug_front_inset_m"))
        self.lug_side_inset_m = float(value("lug_side_inset_m"))
        self.merge_tol_m = float(value("merge_tol_m"))
        self.back_to_back_angle_tol_deg = float(value("back_to_back_angle_tol_deg"))
        self.back_to_back_overlap_ratio = float(value("back_to_back_overlap_ratio"))
        self.status_period_ms = int(value("status_period_ms"))
        self.cleanup_timeout_s = float(value("cleanup_timeout_s"))
        self.cleanup_margin_s = float(value("cleanup_margin_s"))
        self.cleanup_limit_max_s = float(value("cleanup_limit_max_s"))

        self.scan_camera_height_m = float(value("scan_camera_height_m"))
        self.min_camera_height_m = float(value("min_camera_height_m"))
        self.scan_pitch_down_deg = float(value("scan_pitch_down_deg"))
        self.scan_view_down_max_deg = float(value("scan_view_down_max_deg"))
        self.scan_overlap_ratio = float(value("scan_overlap_ratio"))
        self.settle_s = float(value("settle_s"))
        self.image_timeout_s = float(value("image_timeout_s"))
        self.aim_timeout_s = float(value("aim_timeout_s"))

        self.camera_mount_x_m = float(value("camera_mount_x_m"))
        self.camera_mount_y_m = float(value("camera_mount_y_m"))
        self.camera_forward_offset_m = float(value("camera_forward_offset_m"))
        self.camera_height_offset_m = float(value("camera_height_offset_m"))
        self.camera_optical_offset_m = float(value("camera_optical_offset_m"))
        self.camera_pitch_offset_deg = float(value("camera_pitch_offset_deg"))
        self.camera_yaw_offset_deg = float(value("camera_yaw_offset_deg"))
        self.camera_roll_deg = float(value("camera_roll_deg"))
        self._camera_K = np.asarray(value("camera_K"), float).reshape(3, 3)
        self._camera_dist = np.asarray(value("camera_dist"), float)

        self.use_fakes = bool(value("use_fakes"))
        self.fake_fixture = str(value("fake_fixture"))
        self.fake_scene = int(value("fake_scene"))

        self.hve_lift = bool(value("hve_lift"))
        self.lift_host = str(value("lift_host"))
        self.lift_cmd_period_ms = int(value("lift_cmd_period_ms"))
        self.lift_state_timeout_ms = int(value("lift_state_timeout_ms"))

        self.camera_host = str(value("camera_host"))
        self.camera_cmd_period_ms = int(value("camera_cmd_period_ms"))
        self.camera_state_timeout_ms = int(value("camera_state_timeout_ms"))
        self.snapshot_min_interval_ms = int(value("snapshot_min_interval_ms"))

        self.link_grace_ms = int(value("link_grace_ms"))
        self.shot_log_dir = str(value("shot_log_dir"))
        self.shot_save_images = bool(value("shot_save_images"))

        self.status_period_s = max(0.001, self.status_period_ms / 1000.0)

    def _core_parameters(self):
        return {
            "max_distance_default_m": self.max_distance_default_m,
            "top_height_default_m": self.top_height_default_m,
            "two_lug_spacing_min_m": self.two_lug_spacing_min_m,
            "two_lug_spacing_max_m": self.two_lug_spacing_max_m,
            "two_lug_depth_default_m": self.two_lug_depth_default_m,
            "two_lug_depth_std_m": self.two_lug_depth_std_m,
            "panel_depth_min_m": self.panel_depth_min_m,
            "panel_depth_max_m": self.panel_depth_max_m,
            "rect_width_max_m": self.rect_width_max_m,
            "rect_depth_max_m": self.rect_depth_max_m,
            "back_to_back_gap_min_m": self.back_to_back_gap_min_m,
            "back_to_back_gap_max_m": self.back_to_back_gap_max_m,
            "lug_front_inset_m": self.lug_front_inset_m,
            "lug_side_inset_m": self.lug_side_inset_m,
            "merge_tol_m": self.merge_tol_m,
            "back_to_back_angle_tol_deg": self.back_to_back_angle_tol_deg,
            "back_to_back_overlap_ratio": self.back_to_back_overlap_ratio,
            "scan_camera_height_m": self.scan_camera_height_m,
            "min_camera_height_m": self.min_camera_height_m,
            "scan_pitch_down_deg": self.scan_pitch_down_deg,
            "scan_view_down_max_deg": self.scan_view_down_max_deg,
            "scan_overlap_ratio": self.scan_overlap_ratio,
            "settle_s": self.settle_s,
            "image_timeout_s": self.image_timeout_s,
            "aim_timeout_s": self.aim_timeout_s,
            "cleanup_timeout_s": self.cleanup_timeout_s,
            "cleanup_margin_s": self.cleanup_margin_s,
            "cleanup_limit_max_s": self.cleanup_limit_max_s,
            "camera_height_offset_m": self.camera_height_offset_m,
            "camera_pitch_offset_deg": self.camera_pitch_offset_deg,
            "hfov_rad": scan_plan.hfov_from_fx(float(self._camera_K[0, 0])),
            "vfov_rad": scan_plan.vfov_from_fy(float(self._camera_K[1, 1])),
        }

    # ------------------------------------------------------------------ 依頼の経過（WP-SCAN-02）
    def _progress(self, message):
        if self._progress_accepted_at is None:
            return
        elapsed = time.monotonic() - self._progress_accepted_at
        self.get_logger().info("依頼の経過 t=%.1fs: %s" % (elapsed, message))

    # ------------------------------------------------------------------ アクション
    def _on_goal(self, goal_request):
        goal = GoalRequest(
            azimuth_from_rad=float(goal_request.azimuth_from_rad),
            azimuth_span_rad=float(goal_request.azimuth_span_rad),
            max_distance_m=float(goal_request.max_distance_m),
            time_limit_s=float(goal_request.time_limit_s),
            top_height_m=float(goal_request.top_height_m),
            lug_front_inset_m=float(goal_request.lug_front_inset_m),
            lug_side_inset_m=float(goal_request.lug_side_inset_m),
        )
        now = time.monotonic()
        with self._lock:
            # cleanup_done を出すまでは、依頼する側から見てまだ後片付け中
            if self._pending_cleanup:
                self._last_reject_reason = "busy"
                return GoalResponse.REJECT
            reason = self._core.accept(goal, now)
            if reason is not None:
                self._last_reject_reason = reason
                return GoalResponse.REJECT
            self._accepted_stamp = self.get_clock().now().to_msg()
            self._progress_accepted_at = now
            self._progress_shot = 0
            self._progress_retries = 0
            self._progress_last_yaw = None
            self._progress_last_pitch = None
            self._progress_aim_arrived = False
            self._progress_lift_arrived = False
            self._progress_aim_failed = False
            self._progress_frame_failures = 0
            self._progress(
                "受け付け azimuth_span_deg=%.1f time_limit_s=%s"
                % (math.degrees(goal.azimuth_span_rad), goal.time_limit_s)
            )
        return GoalResponse.ACCEPT

    def _on_accepted(self, goal_handle):
        goal_id = bytes(goal_handle.goal_id.uuid)
        with self._lock:
            self._active_handle = goal_handle
            self._active_goal_id = goal_id
            self._active_goal_uuid = goal_handle.goal_id
            self._result_events.setdefault(goal_id, threading.Event())
        goal_handle.execute()

    def _on_cancel(self, goal_handle):
        goal_id = bytes(goal_handle.goal_id.uuid)
        with self._lock:
            if self._active_goal_id != goal_id:
                return CancelResponse.REJECT
            self._events.append(Cancel())
        return CancelResponse.ACCEPT

    def _execute(self, goal_handle):
        """`goal_handle.execute()` から呼ばれる。結果が出るまで待って返す。"""
        goal_id = bytes(goal_handle.goal_id.uuid)
        with self._lock:
            event = self._result_events.setdefault(goal_id, threading.Event())
        while not event.wait(0.1):
            if self._shutdown:
                return LocatePanels.Result()
        with self._lock:
            result = self._results.pop(goal_id, None)
            self._result_events.pop(goal_id, None)
            self._result_returned_at[goal_id] = time.monotonic()
        return result if result is not None else LocatePanels.Result()

    # ------------------------------------------------------------------ 時計
    def _on_timer(self):
        now = time.monotonic()
        with self._lock:
            dt = now - self._last_tick
            self._last_tick = now
            if self._lift is not None:
                self._last_lift = self._lift.advance(dt)
                if self._last_lift.height_m is not None:
                    self._last_height_m = float(self._last_lift.height_m)
                self._events.append(self._last_lift)
            else:
                self._events.append(Tick())
            self._status_published_this_tick = False
            self._drain(now)
            # カメラの状態（着いた・取って代わられた・向けられない）は昇降機の分を
            # 処理したあとで渡す（そのとき出した命令より前の状態を渡さないため）
            self._events.append(self._camera.state())
            self._drain(now)
            self._flush_cleanup(now)
            if not self._status_published_this_tick:
                self._publish_status(now)

    def _drain(self, now):
        while self._events:
            event = self._events.pop(0)
            if self._progress_accepted_at is not None:
                if isinstance(event, LiftState):
                    _prev_lift = self._progress_lift_arrived
                    self._progress_lift_arrived = bool(event.arrived)
                    if event.arrived and not _prev_lift:
                        self._progress("昇降の着き")
                elif isinstance(event, CameraState):
                    if event.arrived:
                        _prev_aim = self._progress_aim_arrived
                        self._progress_aim_arrived = True
                        if not _prev_aim:
                            self._progress(
                                "着いた yaw_deg=%s pitch_deg=%s"
                                % (
                                    None if event.yaw_rad is None else round(math.degrees(event.yaw_rad), 1),
                                    round(math.degrees(event.pitch_down_rad), 1),
                                )
                            )
                    if event.failed:
                        _prev_failed = self._progress_aim_failed
                        self._progress_aim_failed = True
                        if not _prev_failed:
                            self._progress("着かない NOT_ARRIVED")
            _t0 = time.monotonic()
            _commands = self._core.step(event, now)
            _step_s = time.monotonic() - _t0
            for command in _commands:
                self._execute_command(command)
            for _command in _commands:
                if isinstance(_command, SendResult):
                    self._progress("組み立てにかかった時間=%.3fs" % _step_s)
                    if _command.reason == "no_image" and not self._progress_aim_arrived:
                        self._progress("着かない NOT_ARRIVED reason=no_image")
                    self._progress("終わり方 reason=%s" % _command.reason)
                    self._progress_accepted_at = None
            # phase が変わったら、周期を待たずに出す
            if self._core.state != self._last_published_phase:
                self._publish_status(now)

    # ------------------------------------------------------------------ 命令
    def _execute_command(self, command):
        if isinstance(command, (LiftGoto, LiftRelease)):
            self._lift.apply(command)
        elif isinstance(command, CameraPoint):
            if self._progress_accepted_at is not None and self._core.state == LocateCore.RUNNING:
                if command.yaw_rad == self._progress_last_yaw and command.pitch_down_rad == self._progress_last_pitch:
                    self._progress_retries += 1
                else:
                    self._progress_shot += 1
                    self._progress_retries = 0
                self._progress_last_yaw = command.yaw_rad
                self._progress_last_pitch = command.pitch_down_rad
                self._progress_aim_arrived = False
                self._progress_aim_failed = False
                self._progress(
                    "向け始め shot=%d retries=%d yaw_deg=%s pitch_command_deg=%.1f"
                    % (
                        self._progress_shot,
                        self._progress_retries,
                        None if command.yaw_rad is None else round(math.degrees(command.yaw_rad), 1),
                        math.degrees(command.pitch_down_rad),
                    )
                )
            self._camera.point(command.yaw_rad, command.pitch_down_rad)
            self._events.append(self._camera.state())
        elif isinstance(command, CameraRelease):
            self._camera.release()
        elif isinstance(command, RequestFrame):
            self._progress("撮る要求")
            self._handle_frame()
        elif isinstance(command, SendFeedback):
            self._send_feedback(command.phase)
        elif isinstance(command, SendResult):
            self._send_result(command)
        elif isinstance(command, SendCleanupDone):
            self._send_cleanup_done(command)

    def _handle_frame(self):
        # 偽はその場で、本物は別スレッドで終わったあとに `_on_captured` が呼ばれる
        self._camera.capture(self._on_captured)

    def _on_captured(self, verdict, captured):
        """撮れた（または撮れなかった）結果を検出して、出来事として積む。"""
        try:
            events = self._frame_events(verdict, captured)
        except Exception as error:
            self.get_logger().error(
                "静止画の検出・床への戻しで例外: %s: %s" % (type(error).__name__, error)
            )
            events = [FrameDone(0.0, [], False)]
        with self._lock:
            self._events.extend(events)

    def _frame_events(self, verdict, captured):
        if verdict == "pose_unknown":
            # 向きが読めない。`locate_core` は `pose_known: false` を `camera_pose_unknown` にする
            return [dataclasses.replace(self._camera.state(), pose_known=False)]
        if verdict != "use" or captured is None:
            self._progress_frame_failures += 1
            self._progress("静止画の結果 失敗 撮り直し %d 回目" % self._progress_frame_failures)
            yaw = float(self._camera.yaw_rad) if self.use_fakes else 0.0
            return [FrameDone(yaw, [], False)]

        _detect_t0 = time.monotonic()
        if self.use_fakes:
            view = captured["view"]
            keypoints, confidences = self._detector.detect(view)
        else:
            # 昇降部との通信が一瞬途切れても、最後に読めた高さを使う（走査中は昇降機は止まっている）
            if self._last_height_m is None:
                return [FrameDone(float(captured["yaw_rad"]), [], False)]
            self._frame_count += 1
            view = self._frame_count
            keypoints, confidences = self._detector.detect(captured["image"])
        camera = self._camera_parameters(captured)
        top_height = self._core.top_height_m  # 依頼で渡された高さ（省かれたら設定）
        lugs = assemble.lift(
            keypoints,
            confidences,
            camera,
            view,
            top_height,
        )
        self._record_shot(captured, keypoints, confidences, lugs, top_height)
        self._progress(
            "静止画の結果 成功 検出 %d 件 かかった時間=%.3fs"
            % (len(keypoints), time.monotonic() - _detect_t0)
        )
        return [FrameDone(float(captured["yaw_rad"]), lugs, True)]

    def _record_shot(self, captured, keypoints, confidences, lugs, top_height):
        """撮影の記録を書く。書けなくても出来事は変えない（警告は 1 回）。"""
        if not self.shot_log_dir:
            return
        shot = self._shot_count
        self._shot_count += 1
        try:
            if self.use_fakes:
                lift_height = camera_height = pitch = image = None
            else:
                lift_height = float(self._last_height_m)
                camera_height = lift_height + self.camera_height_offset_m
                pitch = float(captured["pitch_down_rad"])
                image = captured["image"] if self.shot_save_images else None
            photo = shot_log.photo_name(shot) if image is not None else None
            record = shot_log.shot_record(
                shot,
                lift_height_m=lift_height,
                camera_height_m=camera_height,
                yaw_rad=captured["yaw_rad"],
                pitch_down_rad=pitch,
                keypoints=keypoints,
                confidences=confidences,
                lugs=lugs,
                photo=photo,
                fit_parameters={
                    "camera_pitch_offset_deg": self.camera_pitch_offset_deg,
                    "camera_yaw_offset_deg": self.camera_yaw_offset_deg,
                    "camera_roll_deg": self.camera_roll_deg,
                    "camera_height_offset_m": self.camera_height_offset_m,
                    "top_height_default_m": top_height,
                },
            )
            shot_log.append_shot(self.shot_log_dir, record, image)
        except Exception as error:
            if not self._shot_log_warned:
                self._shot_log_warned = True
                self.get_logger().warning(
                    "撮影の記録を書けない（以後は記録しない）: %s: %s"
                    % (type(error).__name__, error)
                )

    def _camera_parameters(self, captured):
        """偽のときだけ材料の `T` を使い、本物では `geometry.camera_T` で作る（分岐はここだけ）。

        本物の向きは `state` ではなく静止画の応答ヘッダの値（`captured`）。
        """
        if self.use_fakes:
            return captured["K"], captured["dist"], captured["T"]

        height = float(self._last_height_m) + self.camera_height_offset_m
        T = geometry.camera_T(
            height,
            float(captured["yaw_rad"]),
            float(captured["pitch_down_rad"]),
            self.camera_mount_x_m,
            self.camera_mount_y_m,
            self.camera_forward_offset_m,
            optical_offset_m=self.camera_optical_offset_m,
            pitch_offset_rad=math.radians(self.camera_pitch_offset_deg),
            yaw_offset_rad=math.radians(self.camera_yaw_offset_deg),
            roll_rad=math.radians(self.camera_roll_deg),
        )
        return self._camera_K, self._camera_dist, T

    def _send_feedback(self, phase):
        if self._active_handle is None:
            return
        feedback = LocatePanels.Feedback()
        feedback.phase = str(phase)
        self._active_handle.publish_feedback(feedback)

    def _send_result(self, command):
        goal_id = self._active_goal_id
        if goal_id is None:
            return
        self._results[goal_id] = self._make_result(command)
        event = self._result_events.setdefault(goal_id, threading.Event())
        event.set()

        handle = self._active_handle
        if handle is None:
            return
        if command.reason == "canceled" or handle.is_cancel_requested:
            handle.canceled()
        else:
            handle.succeed()

    def _make_result(self, command):
        result = LocatePanels.Result()
        if self._accepted_stamp is not None:
            result.header.stamp = self._accepted_stamp
        else:
            result.header.stamp = self.get_clock().now().to_msg()
        result.header.frame_id = "base_link"
        result.reason = str(command.reason)
        for top in command.panels:
            panel = PanelTop()
            panel.x_m = float(top["x_m"])
            panel.y_m = float(top["y_m"])
            panel.top_height_m = float(top["top_height_m"])
            panel.height_measured = bool(top["height_measured"])
            panel.depth_measured = bool(top["depth_measured"])
            panel.yaw_rad = float(top["yaw_rad"])
            panel.width_m = float(top["width_m"])
            panel.depth_m = float(top["depth_m"])
            panel.pos_std_m = float(top["pos_std_m"])
            panel.yaw_std_deg = float(top["yaw_std_deg"])
            panel.lugs = int(top["lugs"])
            panel.front_known = bool(top["front_known"])
            panel.front_yaw_rad = float(top["front_yaw_rad"])
            result.panels.append(panel)
        result.seen_from_rad = [float(v) for v in command.seen_from]
        result.seen_span_rad = [float(v) for v in command.seen_span]
        result.cleanup_limit_s = float(command.cleanup_limit_s)
        for lug in getattr(command, "lugs", ()):
            point = LugPoint()
            point.x_m = float(lug["x_m"])
            point.y_m = float(lug["y_m"])
            point.ring_height_m = float(lug["ring_height_m"])
            point.height_measured = bool(lug["height_measured"])
            point.pos_std_m = float(lug["pos_std_m"])
            point.confidence = float(lug["confidence"])
            point.views = int(lug["views"])
            point.ring_yaw_rad = float(lug["ring_yaw_rad"])
            point.ring_yaw_known = bool(lug["ring_yaw_known"])
            point.ring_yaw_std_deg = float(lug["ring_yaw_std_deg"])
            result.lugs.append(point)
        return result

    def _send_cleanup_done(self, command):
        goal_id = self._active_goal_id
        goal_uuid = self._active_goal_uuid
        if goal_id is None or goal_uuid is None:
            return
        self._pending_cleanup.append(
            (goal_id, goal_uuid, str(command.reason), bool(command.lift_restored))
        )

    def _flush_cleanup(self, now):
        if not self._pending_cleanup:
            return
        remaining = []
        published = False
        for goal_id, goal_uuid, reason, lift_restored in self._pending_cleanup:
            returned_at = self._result_returned_at.get(goal_id)
            # 結果が相手に届く前に cleanup_done を出さない（結果のあとに 1 回だけ）
            if returned_at is None or now - returned_at < self.status_period_s:
                remaining.append((goal_id, goal_uuid, reason, lift_restored))
                continue

            message = CleanupDone()
            message.header.stamp = self.get_clock().now().to_msg()
            message.goal_id = goal_uuid
            message.reason = reason
            message.lift_restored = lift_restored
            self._cleanup_pub.publish(message)

            self._result_returned_at.pop(goal_id, None)
            if self._active_goal_id == goal_id:
                self._active_goal_id = None
                self._active_goal_uuid = None
                self._active_handle = None
            published = True
        self._pending_cleanup = remaining
        if published:
            # cleanup_done を出した時点で、依頼する側から見て IDLE に戻る
            self._publish_status(now)

    # ------------------------------------------------------------------ 状態
    def _publish_status(self, now=None):
        message = LocatorStatus()
        message.header.stamp = self.get_clock().now().to_msg()
        message.interface_version = INTERFACE_VERSION
        if self._pending_cleanup:
            # cleanup_done を出すまでは、phase も goal_id も後片付け中のまま見せる
            message.phase = LocateCore.CLEANING
            message.goal_id = self._pending_cleanup[0][1]
        else:
            message.phase = self._core.state
            if message.phase != LocateCore.IDLE and self._active_goal_uuid is not None:
                message.goal_id = self._active_goal_uuid
            else:
                message.goal_id = UUID()
        message.last_reject_reason = self._last_reject_reason
        self._status_pub.publish(message)
        self._last_published_phase = self._core.state
        self._status_published_this_tick = True

    # ------------------------------------------------------------------ 終了
    def destroy_node(self):
        self._shutdown = True
        if isinstance(self._camera, HveCamera):
            self._camera.close()
        if isinstance(self._lift, HveLift):
            self._lift.close()
        for event in list(self._result_events.values()):
            event.set()
        super().destroy_node()


def main(args=None):
    rclpy.init(args=args)
    try:
        node = LocatorNode()
    except Exception:
        rclpy.shutdown()
        raise

    executor = MultiThreadedExecutor()
    executor.add_node(node)
    try:
        executor.spin()
    except KeyboardInterrupt:
        pass
    finally:
        node.destroy_node()
        executor.shutdown()
        rclpy.shutdown()


if __name__ == "__main__":
    main()
