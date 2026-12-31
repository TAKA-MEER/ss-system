"""ノードの配線の試験。ノードを同じプロセスで起動し、rclpy のクライアントから依頼する。"""
import json
import math
import threading
import time
from pathlib import Path

import cv2
import numpy as np
import pytest
import rclpy
from rclpy.action import ActionClient
from rclpy.executors import MultiThreadedExecutor
from rclpy.parameter import Parameter
from rclpy.qos import DurabilityPolicy, QoSProfile, ReliabilityPolicy

from camera_stub_server import CameraStubServer
from lift_stub_server import LiftStubServer
from ss_locator import geometry, locator_node
from ss_locator.locate_core import (
    CameraState,
    FrameDone,
    GoalRequest,
    LiftState,
    LocateCore,
    RequestFrame,
    SendResult,
    Tick,
)
from ss_locator.locator_node import LocatorNode
from ss_msgs.action import LocatePanels
from ss_msgs.msg import CleanupDone, LocatorStatus

FIXTURE = Path(__file__).with_name("fixtures") / "proto_9265d2d.json"

# 試験を速くするため、昇降機の移動量・待ち時間・状態の周期だけを小さくする。
BASE_PARAMETERS = {
    "use_fakes": True,
    "fake_fixture": str(FIXTURE),
    "fake_scene": 0,
    "scan_camera_height_m": 0.2,
    "min_camera_height_m": 0.0,
    "camera_height_offset_m": 0.0,
    "status_period_ms": 100,
    "settle_s": 0.05,
    "cleanup_timeout_s": 10.0,
}


def parameters(**overrides):
    values = dict(BASE_PARAMETERS)
    values.update(overrides)
    return [Parameter(name, value=value) for name, value in values.items()]


PARAMETERS = parameters()

CLEANUP_QOS = QoSProfile(
    depth=10,
    reliability=ReliabilityPolicy.RELIABLE,
    durability=DurabilityPolicy.TRANSIENT_LOCAL,
)
STATUS_QOS = QoSProfile(
    depth=1,
    reliability=ReliabilityPolicy.RELIABLE,
    durability=DurabilityPolicy.TRANSIENT_LOCAL,
)


@pytest.fixture(scope="module", autouse=True)
def ros_context():
    rclpy.init()
    yield
    rclpy.shutdown()


def stamp_ns(stamp):
    return int(stamp.sec) * 1_000_000_000 + int(stamp.nanosec)


class HeldResultNode(LocatorNode):
    """結果を返す直前で止め、cleanup_done との順序を確かめられるようにする。"""

    def __init__(self, **kwargs):
        self.result_ready = threading.Event()
        self.release_result = threading.Event()
        super().__init__(**kwargs)

    def _execute(self, goal_handle):
        goal_id = bytes(goal_handle.goal_id.uuid)
        with self._lock:
            event = self._result_events.setdefault(goal_id, threading.Event())
        while not event.wait(0.1):
            if self._shutdown:
                return LocatePanels.Result()
        self.result_ready.set()
        self.release_result.wait(5.0)
        with self._lock:
            result = self._results.pop(goal_id, None)
            self._result_events.pop(goal_id, None)
            self._result_returned_at[goal_id] = time.monotonic()
        return result if result is not None else LocatePanels.Result()

    def destroy_node(self):
        self.release_result.set()
        super().destroy_node()


class Rig:
    def __init__(self, node_class=LocatorNode, parameter_overrides=None):
        overrides = PARAMETERS if parameter_overrides is None else parameter_overrides
        self.node = node_class(parameter_overrides=overrides)
        self.client_node = rclpy.create_node("locator_test_client")
        self.executor = MultiThreadedExecutor(num_threads=4)
        self.executor.add_node(self.node)
        self.executor.add_node(self.client_node)
        self.thread = threading.Thread(target=self.executor.spin, daemon=True)
        self.thread.start()

        self.lock = threading.Lock()
        self.cleanups = []
        self.statuses = []
        self.result_times = {}

        self.client = ActionClient(self.client_node, LocatePanels, "/ss/locate/panels")
        self.cleanup_sub = self.client_node.create_subscription(
            CleanupDone, "/ss/locate/cleanup_done", self._on_cleanup, CLEANUP_QOS
        )
        self.status_sub = self.client_node.create_subscription(
            LocatorStatus, "/ss/locate/status", self._on_status, STATUS_QOS
        )

        start = time.monotonic()
        while not self.client.server_is_ready():
            if time.monotonic() - start > 10.0:
                raise AssertionError("action server が見つからない")
            time.sleep(0.05)

    def _on_cleanup(self, message):
        with self.lock:
            self.cleanups.append((time.monotonic(), message))

    def _on_status(self, message):
        with self.lock:
            self.statuses.append((time.monotonic(), message))

    def wait_future(self, future, timeout):
        start = time.monotonic()
        while not future.done():
            if time.monotonic() - start > timeout:
                raise AssertionError("future が終わらない")
            time.sleep(0.01)
        return future.result()

    def wait_until(self, predicate, timeout, message):
        start = time.monotonic()
        while time.monotonic() - start < timeout:
            with self.lock:
                if predicate():
                    return
            time.sleep(0.01)
        raise AssertionError(message)

    def send_goal(self, **overrides):
        goal = LocatePanels.Goal()
        goal.azimuth_from_rad = float(overrides.get("azimuth_from_rad", -math.pi))
        goal.azimuth_span_rad = float(overrides.get("azimuth_span_rad", 2.0 * math.pi))
        goal.max_distance_m = float(overrides.get("max_distance_m", 0.0))
        goal.time_limit_s = float(overrides.get("time_limit_s", 30.0))
        for name in ("top_height_m", "lug_front_inset_m", "lug_side_inset_m"):
            setattr(goal, name, float(overrides.get(name, 0.0)))
        return self.wait_future(self.client.send_goal_async(goal), 10.0)

    def get_result(self, goal_handle, timeout=30.0):
        goal_id = bytes(goal_handle.goal_id.uuid)
        future = goal_handle.get_result_async()

        def record_time(_):
            with self.lock:
                self.result_times[goal_id] = time.monotonic()

        future.add_done_callback(record_time)
        return self.wait_future(future, timeout).result

    def close(self):
        self.executor.shutdown(timeout_sec=5.0)
        self.thread.join(timeout=5.0)
        self.client.destroy()
        self.client_node.destroy_node()
        self.node.destroy_node()


def test_node_cleanup_after_result():
    rig = Rig()
    try:
        goal_handle = rig.send_goal()
        assert goal_handle.accepted

        result = rig.get_result(goal_handle)
        assert result.reason == "completed"
        assert len(result.panels) >= 1

        rig.wait_until(lambda: len(rig.cleanups) >= 1, 10.0, "cleanup_done が来ない")
        with rig.lock:
            cleanup_time, cleanup = rig.cleanups[0]
            result_time = rig.result_times[bytes(goal_handle.goal_id.uuid)]

        assert bytes(cleanup.goal_id.uuid) == bytes(goal_handle.goal_id.uuid)
        assert cleanup.reason == result.reason
        assert cleanup.lift_restored is True
        assert cleanup_time > result_time

        time.sleep(0.5)
        with rig.lock:
            assert len(rig.cleanups) == 1
    finally:
        rig.close()


def test_node_result_has_cleanup_limit():
    rig = Rig()
    try:
        goal_handle = rig.send_goal()
        assert goal_handle.accepted
        result = rig.get_result(goal_handle)
        assert result.reason == "completed"
        limit = result.cleanup_limit_s
        assert 0.0 < limit <= 200.0

        rig.wait_until(lambda: len(rig.cleanups) >= 1, limit, "cleanup_done が来ない")
        with rig.lock:
            cleanup_time = rig.cleanups[0][0]
            result_time = rig.result_times[bytes(goal_handle.goal_id.uuid)]
        assert cleanup_time - result_time <= limit
    finally:
        rig.close()


def test_node_interface_version():
    rig = Rig()
    try:
        rig.wait_until(lambda: len(rig.statuses) >= 1, 3.0, "status が来ない")
        with rig.lock:
            assert rig.statuses[-1][1].interface_version == "6"
    finally:
        rig.close()


def _panel_dict(depth_measured):
    return {
        "x_m": 2.0, "y_m": 0.0, "top_height_m": 2.35, "height_measured": False,
        "depth_measured": depth_measured, "yaw_rad": 0.0, "width_m": 0.8,
        "depth_m": 0.9, "pos_std_m": 0.04, "yaw_std_deg": 2.1, "lugs": 4,
        "front_known": False, "front_yaw_rad": 0.0,
    }


def test_node_result_depth_measured():
    rig = Rig()
    try:
        goal_handle = rig.send_goal()
        assert goal_handle.accepted
        result = rig.get_result(goal_handle)
        assert result.reason == "completed"
        assert len(result.panels) >= 1
        for panel in result.panels:
            assert isinstance(panel.depth_measured, bool)

        # `make_panel_tops` の返す盤と同じキーの dict（true と false の両方）を通し、
        # 口の値がそのまま出ることを確かめる
        from types import SimpleNamespace

        tops = [_panel_dict(True), _panel_dict(False)]
        command = SimpleNamespace(
            reason="completed", panels=tops, seen_from=[], seen_span=[],
            cleanup_limit_s=1.0,
        )
        made = rig.node._make_result(command)
        assert [panel.depth_measured for panel in made.panels] == [True, False]
    finally:
        rig.close()


def _lug_dict():
    return {"x_m": 2.0, "y_m": 0.5, "ring_height_m": 2.3865, "height_measured": False,
            "pos_std_m": 0.01, "confidence": 0.9, "views": 2,
            "ring_yaw_rad": 2.9, "ring_yaw_known": True, "ring_yaw_std_deg": 3.5}


def test_node_result_lugs():
    rig = Rig()
    try:
        goal_handle = rig.send_goal()
        assert goal_handle.accepted
        result = rig.get_result(goal_handle)
        assert result.reason == "completed"
        assert len(result.lugs) >= 1
        for lug in result.lugs:
            assert lug.height_measured is False
            assert lug.ring_height_m == pytest.approx(2.35 + 0.0365)
            assert lug.views >= 1
            assert lug.ring_yaw_known is True
            assert 0.0 <= lug.ring_yaw_rad < math.pi
            assert lug.ring_yaw_std_deg >= 8.0
        # 本番の _make_result の経路: SendResult.lugs と欄ごとに一致する
        from types import SimpleNamespace
        lug = _lug_dict()
        command = SimpleNamespace(reason="completed", panels=[], seen_from=[], seen_span=[],
                                  cleanup_limit_s=1.0, lugs=[lug])
        made = rig.node._make_result(command)
        assert len(made.lugs) == 1
        point = made.lugs[0]
        assert point.x_m == pytest.approx(lug["x_m"])
        assert point.y_m == pytest.approx(lug["y_m"])
        assert point.ring_height_m == pytest.approx(lug["ring_height_m"])
        assert point.height_measured is False
        assert point.pos_std_m == pytest.approx(lug["pos_std_m"])
        assert point.confidence == pytest.approx(lug["confidence"])
        assert point.views == lug["views"]
        assert point.ring_yaw_rad == pytest.approx(lug["ring_yaw_rad"])
        assert point.ring_yaw_known is True
        assert point.ring_yaw_std_deg == pytest.approx(lug["ring_yaw_std_deg"])
    finally:
        rig.close()


@pytest.mark.parametrize("missing", ["views", "ring_yaw_rad", "ring_yaw_known", "ring_yaw_std_deg"])
def test_node_result_missing_lug_key(missing):
    rig = Rig()
    try:
        from types import SimpleNamespace
        lug = _lug_dict()
        del lug[missing]
        command = SimpleNamespace(reason="completed", panels=[], seen_from=[], seen_span=[],
                                  cleanup_limit_s=1.0, lugs=[lug])
        with pytest.raises(KeyError):
            rig.node._make_result(command)
    finally:
        rig.close()


def test_node_result_missing_depth_measured():
    rig = Rig()
    try:
        from types import SimpleNamespace

        top = _panel_dict(True)
        del top["depth_measured"]
        command = SimpleNamespace(
            reason="completed", panels=[top], seen_from=[], seen_span=[],
            cleanup_limit_s=1.0,
        )
        with pytest.raises(KeyError):
            rig.node._make_result(command)
    finally:
        rig.close()


def test_node_two_lug_parameters():
    rig = Rig()
    try:
        params = rig.node._core_parameters()
        assert params["two_lug_spacing_min_m"] == pytest.approx(0.5)
        assert params["two_lug_spacing_max_m"] == pytest.approx(0.8)
        assert params["two_lug_depth_default_m"] == pytest.approx(0.86)
        assert params["two_lug_depth_std_m"] == pytest.approx(0.046)
        assert params["panel_depth_min_m"] == pytest.approx(0.70)
        assert params["panel_depth_max_m"] == pytest.approx(1.02)
        assert params["back_to_back_gap_min_m"] == pytest.approx(0.05)
        assert params["back_to_back_gap_max_m"] == pytest.approx(0.35)
        assert params["lug_front_inset_m"] == pytest.approx(0.135)
        assert params["lug_side_inset_m"] == pytest.approx(0.025)
        assert params["merge_tol_m"] == pytest.approx(0.10)
        assert params["back_to_back_angle_tol_deg"] == pytest.approx(10.0)
        assert params["back_to_back_overlap_ratio"] == pytest.approx(0.5)
    finally:
        rig.close()


def test_node_inset_overrides():
    """模擬盤の寸法に上書きした値が、入れ替わらずに `locate_core` へ渡る。"""
    rig = Rig(parameter_overrides=parameters(lug_front_inset_m=0.05, lug_side_inset_m=0.08))
    try:
        params = rig.node._core_parameters()
        assert params["lug_front_inset_m"] == pytest.approx(0.05)
        assert params["lug_side_inset_m"] == pytest.approx(0.08)
    finally:
        rig.close()


def test_node_goal_dimensions(tmp_path, monkeypatch):
    """依頼の寸法が、本番の経路で返す盤・金具を床へ戻す高さ・撮影の記録に効く。"""
    heights = []
    real_lift = locator_node.assemble.lift

    def spy(keypoints, confidences, camera, view, top_height):
        heights.append(top_height)
        return real_lift(keypoints, confidences, camera, view, top_height)

    monkeypatch.setattr(locator_node.assemble, "lift", spy)
    rig = Rig(parameter_overrides=parameters(shot_log_dir=str(tmp_path)))

    def ask(**dimensions):
        heights.clear()
        count = len(rig.cleanups)
        handle = rig.send_goal(**dimensions)
        assert handle.accepted
        result = rig.get_result(handle)
        assert result.reason == "completed" and result.panels
        rig.wait_until(lambda: len(rig.cleanups) > count, 10.0, "cleanup_done が来ない")
        return result, {round(h, 4) for h in heights}

    try:
        base, used = ask(top_height_m=2.30)
        assert used == {2.30}
        given, used = ask(top_height_m=2.30, lug_front_inset_m=0.145, lug_side_inset_m=0.045)
        assert used == {2.30}
        assert len(given.panels) == len(base.panels)
        assert any(p.depth_measured for p in base.panels)
        # 偽のデータの盤は機体の真下にあり、どちらの辺が幅になるかは盤ごとに違う
        for a, b in zip(base.panels, given.panels):
            assert b.top_height_m == pytest.approx(2.30)
            if a.depth_measured:
                grown = sorted([b.width_m - a.width_m, b.depth_m - a.depth_m])
                assert grown == pytest.approx([0.02, 0.04], abs=1e-4)
        goal = rig.node._core._goal
        assert goal.lug_front_inset_m == pytest.approx(0.145)
        assert goal.lug_side_inset_m == pytest.approx(0.045)

        # 省けば設定に戻る
        plain, used = ask()
        assert used == {2.35}
        assert plain.panels[0].top_height_m == pytest.approx(2.35)

        records = [json.loads(line) for line in
                   (tmp_path / "shots.jsonl").read_text(encoding="utf-8").splitlines()]
        def recorded(record):
            return {**record, **record.get("fit_parameters", {})}["top_height_default_m"]

        assert recorded(records[0]) == pytest.approx(2.30)
        assert recorded(records[-1]) == pytest.approx(2.35)

        assert not rig.send_goal(lug_side_inset_m=-0.1).accepted
        rig.wait_until(lambda: rig.statuses[-1][1].last_reject_reason == "bad_dimensions",
                       5.0, "拒否の理由が出ない")
    finally:
        rig.close()


def test_node_rect_parameters_reach_group():
    """ノードの設定 → `locate_core` → `assemble` → `group` まで実際に渡る。

    `rect_depth_max_m` を 1.2 にすると、奥行き 2.4 の盤は組まれずに終わる。
    """
    rig = Rig(parameter_overrides=parameters(rect_depth_max_m=1.2))
    try:
        params = rig.node._core_parameters()
        assert params["rect_width_max_m"] == pytest.approx(1.5)
        assert params["rect_depth_max_m"] == pytest.approx(1.2)

        core = LocateCore(params)
        core.step(LiftState(1.9, False, "none", 10.0, 10.0), 0.0)
        core.step(CameraState(0.0, 0.1), 0.0)
        assert core.accept(GoalRequest(0.0, 2.0 * math.pi, 0.0, 120.0), 0.0) is None
        core.step(Tick(), 0.0)
        core.step(LiftState(params["scan_camera_height_m"], True, "none", 10.0, 10.0), 1.0)
        assert core.stage == LocateCore.SCANNING

        # 奥行き 2.4・幅 1.4 の盤の四隅（上限 1.2 では組まない）
        obs = [
            {"view": view, "p": np.array(point, float), "axis": 0.0,
             "s_axis": 1.0, "s_pos": 0.01, "conf": 1.0, "dist": 2.0}
            for view, point in enumerate(
                [(2.6 - 1.1325, -0.6325), (2.6 - 1.1325, 0.6325),
                 (2.6 + 1.1325, 0.6325), (2.6 + 1.1325, -0.6325)]
            )
        ]
        results = []
        now = 2.0
        for shot in range(len(core._shots)):
            core.step(CameraState(0.0, 0.1, arrived=True), now)
            commands = core.step(Tick(), now + params["settle_s"])
            assert any(isinstance(c, RequestFrame) for c in commands)
            commands = core.step(
                FrameDone(0.0, obs if shot == 0 else [], True),
                now + params["settle_s"] + 0.1,
            )
            results.extend(c for c in commands if isinstance(c, SendResult))
            now += 1.0
        assert len(results) == 1
        assert results[0].reason == "lugs_ungrouped"
        assert results[0].panels == []
    finally:
        rig.close()


def _run_locate_core(params, obs):
    """`LocateCore` を走査の終わりまで進め、`SendResult` の一覧を返す。"""
    core = LocateCore(params)
    core.step(LiftState(1.9, False, "none", 10.0, 10.0), 0.0)
    core.step(CameraState(0.0, 0.1), 0.0)
    assert core.accept(GoalRequest(0.0, 2.0 * math.pi, 0.0, 120.0), 0.0) is None
    core.step(Tick(), 0.0)
    core.step(LiftState(params["scan_camera_height_m"], True, "none", 10.0, 10.0), 1.0)
    assert core.stage == LocateCore.SCANNING
    results = []
    now = 2.0
    for shot in range(len(core._shots)):
        core.step(CameraState(0.0, 0.1, arrived=True), now)
        commands = core.step(Tick(), now + params["settle_s"])
        assert any(isinstance(c, RequestFrame) for c in commands)
        commands = core.step(
            FrameDone(0.0, obs if shot == 0 else [], True),
            now + params["settle_s"] + 0.1,
        )
        results.extend(c for c in commands if isinstance(c, SendResult))
        now += 1.0
    return results


def test_node_rect_parameters_group_large_panel():
    """既定の設定（幅 1.5・奥行き 2.5）では奥行き 2.4・幅 1.4 の盤が組まれて返る。

    `locate_core` が `assemble` へ渡す 2 つの引数の順を取り違えると組まれない
    （幅と奥行きの上限の入れ替えをこの試験で縛る）。
    """
    rig = Rig()
    try:
        params = rig.node._core_parameters()
        assert params["rect_width_max_m"] == pytest.approx(1.5)
        assert params["rect_depth_max_m"] == pytest.approx(2.5)

        obs = [
            {"view": view, "p": np.array(point, float), "axis": 0.0,
             "s_axis": 1.0, "s_pos": 0.01, "conf": 1.0, "dist": 2.0}
            for view, point in enumerate(
                # 縁から前後 0.135・左右 0.025 内側（設定の既定）
                [(2.6 - 1.065, -0.675), (2.6 - 1.065, 0.675),
                 (2.6 + 1.065, 0.675), (2.6 + 1.065, -0.675)]
            )
        ]
        results = _run_locate_core(params, obs)
        assert len(results) == 1
        result = results[0]
        assert result.reason == "completed"
        assert len(result.panels) == 1
        panel = result.panels[0]
        assert panel["lugs"] == 4
        assert panel["depth_measured"] is True
        assert (panel["x_m"], panel["y_m"]) == pytest.approx((2.6, 0.0), abs=0.05)
        assert panel["width_m"] == pytest.approx(1.4, abs=0.05)
        assert panel["depth_m"] == pytest.approx(2.4, abs=0.05)
    finally:
        rig.close()


def test_node_passes_vfov():
    rig = Rig()
    try:
        from ss_locator import scan_plan

        params = rig.node._core_parameters()
        # camera_K の fy（[1, 1]）から縦の画角を求めて渡す（既定の K は fx = fy）
        assert params["vfov_rad"] == pytest.approx(
            scan_plan.vfov_from_fy(float(rig.node._camera_K[1, 1]))
        )
        assert params["scan_view_down_max_deg"] == pytest.approx(70.0)
    finally:
        rig.close()


def test_node_busy_reject():
    rig = Rig()
    try:
        first = rig.send_goal()
        assert first.accepted

        running = rig.send_goal()
        assert not running.accepted

        result = rig.get_result(first)
        assert result.reason == "completed"

        cleaning = rig.send_goal()
        assert not cleaning.accepted

        rig.wait_until(
            lambda: any(message.last_reject_reason == "busy" for _, message in rig.statuses),
            5.0,
            "last_reject_reason が busy にならない",
        )

        with rig.lock:
            phases = [message.phase for _, message in rig.statuses]
        # phase が変わった時点でも status を出す
        assert "RUNNING" in phases
        assert "CLEANING" in phases
    finally:
        rig.close()


def test_node_status_period():
    rig = Rig()
    try:
        rig.wait_until(lambda: len(rig.statuses) >= 8, 3.0, "status が来ない")
        with rig.lock:
            samples = list(rig.statuses)

        assert all(message.interface_version == "6" for _, message in samples)
        assert samples[-1][1].phase == "IDLE"

        times = [stamp for stamp, _ in samples]
        intervals = [b - a for a, b in zip(times, times[1:])]
        # 最初の 1 件は transient_local で残っていたものをすぐ受け取るので、2 件目以降で見る
        steady = intervals[1:]
        assert steady
        assert max(steady) < 0.4
        mean = sum(steady) / len(steady)
        assert 0.05 <= mean <= 0.2
    finally:
        rig.close()


def test_node_cleanup_immediate_ordering():
    # 人の割り込みなら、結果と後片付けの完了が同じ step で出る（昇降機は戻さない）
    rig = Rig(
        node_class=HeldResultNode,
        parameter_overrides=parameters(status_period_ms=1000),
    )
    try:
        goal_handle = rig.send_goal()
        assert goal_handle.accepted
        goal_start_ns = rig.node.get_clock().now().nanoseconds

        # 昇降機を動かし始めてから人の割り込みを入れる
        rig.wait_until(
            lambda: any(message.phase == "RUNNING" for _, message in rig.statuses),
            5.0,
            "RUNNING にならない",
        )
        with rig.node._lock:
            rig.node._lift.take_over()

        assert rig.node.result_ready.wait(5.0), "結果が用意されない"

        # 結果をまだ返していないあいだは cleanup_done を出さない
        time.sleep(1.2)
        with rig.lock:
            assert rig.cleanups == []

        # 後片付けが終わる前に出した依頼は busy で拒否する
        blocked = rig.send_goal()
        assert not blocked.accepted

        rig.node.release_result.set()
        result = rig.get_result(goal_handle)
        assert result.reason == "human_override"

        # 結果を受け取った直後も、cleanup_done までは受け付けない
        rejected = rig.send_goal()
        assert not rejected.accepted

        rig.wait_until(
            lambda: any(message.last_reject_reason == "busy" for _, message in rig.statuses),
            5.0,
            "last_reject_reason が busy にならない",
        )
        rig.wait_until(lambda: len(rig.cleanups) >= 1, 10.0, "cleanup_done が来ない")

        with rig.lock:
            cleanup_time, cleanup = rig.cleanups[0]
            result_time = rig.result_times[bytes(goal_handle.goal_id.uuid)]
            statuses = list(rig.statuses)

        assert cleanup_time > result_time
        assert bytes(cleanup.goal_id.uuid) == bytes(goal_handle.goal_id.uuid)
        assert cleanup.reason == "human_override"
        assert cleanup.lift_restored is False

        cleanup_ns = stamp_ns(cleanup.header.stamp)
        for status_time, status in statuses:
            status_ns = stamp_ns(status.header.stamp)
            if status_ns < goal_start_ns:
                continue
            # cleanup_done より前に IDLE を出していない。
            # 配信順が入れ替わっても見分けられるよう、刻印で比べる。
            if status_time < cleanup_time and status.phase == "IDLE":
                assert status_ns >= cleanup_ns
        assert any(
            status.phase == "IDLE" and stamp_ns(status.header.stamp) >= cleanup_ns
            for _, status in statuses
        )
        assert any(status.last_reject_reason == "busy" for _, status in statuses)
    finally:
        rig.close()


def test_node_uses_hve_lift():
    # 昇降機だけ HveLift。小さなサーバを昇降部に見立てる
    server = LiftStubServer()
    server.start()
    server.set_settings(
        {
            "lift_up": {"min": 10, "max": 60, "init": 30},
            "lift_down": {"min": 10, "max": 60, "init": 20},
        }
    )
    base_state = {
        "t": "state",
        "height_mm": 0,
        "height_ok": True,
        "owner": None,
        "owner_name": None,
        "owner_operator": None,
        "goto": None,
    }
    server.set_auto_state(base_state)
    rig = Rig(
        parameter_overrides=parameters(
            hve_lift=True,
            lift_host="127.0.0.1:%d" % server.port,
            lift_cmd_period_ms=50,
            lift_state_timeout_ms=500,
        )
    )

    def goto_messages():
        return [m for m in server.messages if m.get("t") == "goto"]

    try:
        rig.wait_until(
            lambda: rig.node._last_lift.height_m is not None, 10.0, "高さが届かない"
        )
        goal_handle = rig.send_goal()
        assert goal_handle.accepted

        rig.wait_until(lambda: goto_messages(), 10.0, "goto が届かない")
        first = goto_messages()[0]
        assert first["target_mm"] == 200
        assert first["speed"] == 30

        # 人が操作を始めた
        human = dict(base_state)
        human["owner"] = "ui"
        human["owner_operator"] = "human"
        server.set_auto_state(human)

        result = rig.get_result(goal_handle, timeout=15.0)
        assert result.reason == "human_override"

        count = len(goto_messages())
        time.sleep(0.5)
        assert len(goto_messages()) == count  # そのあと goto は届かない
    finally:
        rig.close()
        server.stop()


def test_node_camera_taken_over():
    # 偽のカメラを取って代わられた状態にすると、毎周期渡す状態から human_override になる
    # （CameraPoint の直後に渡す state() では伝わらない。昇降機を上げている間に入れる）
    rig = Rig()
    try:
        goal_handle = rig.send_goal()
        assert goal_handle.accepted
        rig.wait_until(
            lambda: any(message.phase == "RUNNING" for _, message in rig.statuses),
            5.0,
            "RUNNING にならない",
        )
        with rig.node._lock:
            rig.node._camera.take_over()

        result = rig.get_result(goal_handle)
        assert result.reason == "human_override"

        rig.wait_until(lambda: len(rig.cleanups) >= 1, 10.0, "cleanup_done が来ない")
        with rig.lock:
            cleanup = rig.cleanups[0][1]
        assert cleanup.reason == "human_override"
        assert cleanup.lift_restored is False
    finally:
        rig.close()


# ---------------------------------------------------------------- 本物の道（use_fakes: false）
class _NoLugDetector:
    """学習済みモデルを読まない偽の検出器（`locator_node.Detector` の差し替え先）。"""

    def __init__(self, model_file, model_sha256, imgsz, conf):
        pass

    def detect(self, image):
        return np.zeros((0, 4, 2), np.float32), np.zeros((0,), np.float32)


REAL_LIFT_STATE = {
    "t": "state",
    "height_mm": 0,
    "height_ok": True,
    "owner": None,
    "owner_name": None,
    "owner_operator": None,
    "goto": None,
}
REAL_LIFT_SETTINGS = {
    "lift_up": {"min": 10, "max": 60, "init": 30},
    "lift_down": {"min": 10, "max": 60, "init": 20},
}


def _jpeg():
    ok, encoded = cv2.imencode(".jpg", np.full((720, 1280, 3), 128, np.uint8))
    assert ok
    return encoded.tobytes()


def _real_parameters(lift_server, camera_host, **overrides):
    values = dict(
        use_fakes=False,
        lift_host="127.0.0.1:%d" % lift_server.port,
        lift_cmd_period_ms=50,
        lift_state_timeout_ms=500,
        camera_host=camera_host,
        camera_cmd_period_ms=50,
        camera_state_timeout_ms=500,
        snapshot_min_interval_ms=100,
        scan_camera_height_m=0.2,
        camera_height_offset_m=0.05,
        camera_mount_x_m=0.1,
        camera_mount_y_m=-0.2,
        camera_forward_offset_m=0.03,
    )
    values.update(overrides)
    return parameters(**values)


def _start_lift_server():
    server = LiftStubServer()
    server.start()
    server.set_settings(REAL_LIFT_SETTINGS)
    server.set_auto_state(REAL_LIFT_STATE)
    return server


def test_node_real_path_uses_camera_T(monkeypatch):
    monkeypatch.setattr(locator_node, "Detector", _NoLugDetector)
    calls = []

    def spy_lift(keypoints, confidences, camera, view, top_height):
        calls.append(camera)
        return []

    monkeypatch.setattr(locator_node.assemble, "lift", spy_lift)

    lift_server = _start_lift_server()
    camera_server = CameraStubServer()
    camera_server.start()
    # state の向き（yaw 10°・pitch -20°）と、応答ヘッダの向き（yaw 30°・pitch -35°）を変えておく
    camera_server.set_auto_state(
        {
            "t": "state",
            "seq": 1,
            "boot_id": "boot-1",
            "pitch_deg": -20.0,
            "yaw_deg": 10.0,
            "yaw_zeroed": True,
            "yaw_dps": 10.0,
            "owner": None,
            "owner_name": None,
            "owner_operator": None,
            "aim": None,
        },
        arrive_on_aim=True,
    )
    camera_server.set_snapshots(
        [
            (
                200,
                {
                    "X-Boot-Id": "boot-1",
                    "X-Yaw-Deg": 30.0,
                    "X-Pitch-Deg": -35.0,
                    "X-Still-Ms": 1000,
                    "X-Frame-Age-Ms": 10,
                },
                _jpeg(),
            )
        ]
    )
    rig = Rig(
        parameter_overrides=_real_parameters(
            lift_server, "127.0.0.1:%d" % camera_server.port,
            camera_optical_offset_m=0.07,
            camera_pitch_offset_deg=-2.6,
            camera_yaw_offset_deg=-5.4,
            camera_roll_deg=4.1,
        )
    )
    try:
        rig.wait_until(
            lambda: rig.node._core._lift is not None
            and rig.node._core._lift.height_m is not None
            and rig.node._core._camera is not None
            and rig.node._core._camera.pose_known,
            10.0,
            "昇降部・カメラの状態が届かない",
        )
        goal_handle = rig.send_goal(azimuth_from_rad=0.0, azimuth_span_rad=0.3)
        assert goal_handle.accepted

        def gotos():
            return [m for m in lift_server.messages if m.get("t") == "goto"]

        rig.wait_until(lambda: gotos(), 10.0, "goto が届かない")
        target_mm = gotos()[0]["target_mm"]
        assert target_mm == 150  # 0.2 - camera_height_offset_m
        arrived = dict(REAL_LIFT_STATE)
        arrived["height_mm"] = target_mm
        arrived["goto"] = {
            "by": "ss", "press": gotos()[0]["press"], "target_mm": target_mm,
            "status": "ARRIVED", "reason": "NONE",
        }
        lift_server.set_auto_state(arrived)

        result = rig.get_result(goal_handle, timeout=20.0)
        assert calls, "金具を床に戻す処理が呼ばれない"
        K, dist, T = calls[0]
        expected = geometry.camera_T(
            0.15 + 0.05, math.radians(30.0), math.radians(35.0), 0.1, -0.2, 0.03,
            optical_offset_m=0.07,
            pitch_offset_rad=math.radians(-2.6),
            yaw_offset_rad=math.radians(-5.4),
            roll_rad=math.radians(4.1),
        )
        assert np.allclose(T, expected)
        assert np.allclose(K, rig.node._camera_K)
        assert np.allclose(dist, rig.node._camera_dist)
    finally:
        rig.close()
        camera_server.stop()
        lift_server.stop()


def test_node_real_path_no_camera(monkeypatch):
    monkeypatch.setattr(locator_node, "Detector", _NoLugDetector)
    lift_server = _start_lift_server()
    rig = Rig(parameter_overrides=_real_parameters(lift_server, "127.0.0.1:1"))
    try:
        rig.wait_until(
            lambda: rig.node._core._lift is not None
            and rig.node._core._lift.height_m is not None,
            10.0,
            "昇降部の状態が届かない",
        )
        goal_handle = rig.send_goal(azimuth_from_rad=0.0, azimuth_span_rad=0.3)
        assert goal_handle.accepted
        result = rig.get_result(goal_handle, timeout=15.0)
        assert result.reason == "camera_pose_unknown"
        time.sleep(0.3)
        # 昇降機を動かしていない
        assert [m for m in lift_server.messages if m.get("t") == "goto"] == []
    finally:
        rig.close()
        lift_server.stop()


def test_node_real_path_snapshot_pose_unknown(monkeypatch):
    # 静止画の応答の X-Boot-Id が state の boot_id と違う（撮っている間に再起動した）
    monkeypatch.setattr(locator_node, "Detector", _NoLugDetector)
    lift_server = _start_lift_server()
    camera_server = CameraStubServer()
    camera_server.start()
    camera_server.set_auto_state(
        {
            "t": "state",
            "seq": 1,
            "boot_id": "boot-1",
            "pitch_deg": -20.0,
            "yaw_deg": 10.0,
            "yaw_zeroed": True,
            "yaw_dps": 10.0,
            "owner": None,
            "owner_name": None,
            "owner_operator": None,
            "aim": None,
        },
        arrive_on_aim=True,
    )
    camera_server.set_snapshots(
        [
            (
                200,
                {
                    "X-Boot-Id": "boot-2",
                    "X-Yaw-Deg": 30.0,
                    "X-Pitch-Deg": -35.0,
                    "X-Still-Ms": 1000,
                    "X-Frame-Age-Ms": 10,
                },
                _jpeg(),
            )
        ]
    )
    rig = Rig(
        parameter_overrides=_real_parameters(
            lift_server, "127.0.0.1:%d" % camera_server.port
        )
    )
    try:
        rig.wait_until(
            lambda: rig.node._core._lift is not None
            and rig.node._core._lift.height_m is not None
            and rig.node._core._camera is not None
            and rig.node._core._camera.pose_known,
            10.0,
            "昇降部・カメラの状態が届かない",
        )
        goal_handle = rig.send_goal(azimuth_from_rad=0.0, azimuth_span_rad=0.3)
        assert goal_handle.accepted

        def gotos():
            return [m for m in lift_server.messages if m.get("t") == "goto"]

        rig.wait_until(lambda: gotos(), 10.0, "goto が届かない")
        target_mm = gotos()[0]["target_mm"]
        arrived = dict(REAL_LIFT_STATE)
        arrived["height_mm"] = target_mm
        arrived["goto"] = {
            "by": "ss", "press": gotos()[0]["press"], "target_mm": target_mm,
            "status": "ARRIVED", "reason": "NONE",
        }
        lift_server.set_auto_state(arrived)

        result = rig.get_result(goal_handle, timeout=20.0)
        assert result.reason == "camera_pose_unknown"
    finally:
        rig.close()
        camera_server.stop()
        lift_server.stop()


class _FakeLogger:
    def __init__(self):
        import threading as _t
        self.messages = []
        self._lock = _t.Lock()

    def debug(self, message):
        with self._lock:
            self.messages.append(str(message))

    def info(self, message):
        with self._lock:
            self.messages.append(str(message))

    def warning(self, message):
        with self._lock:
            self.messages.append(str(message))

    def error(self, message):
        with self._lock:
            self.messages.append(str(message))


def _attach_logger(rig):
    logger = _FakeLogger()
    rig.node.get_logger = lambda: logger
    return logger


def test_node_passes_pitch_offset():
    time.sleep(1.0)
    rig = Rig(parameter_overrides=parameters(camera_pitch_offset_deg=12.75))
    try:
        params = rig.node._core_parameters()
        assert params["camera_pitch_offset_deg"] == pytest.approx(12.75)
        # ノードの設定が core に効く（既定の K は fy=1082 なので断は 20°・51.6°）
        vfov = __import__("ss_locator.scan_plan", fromlist=["vfov_from_fy"]).vfov_from_fy(
            float(rig.node._camera_K[1, 1])
        )
        goal_handle = rig.send_goal(azimuth_from_rad=0.0, azimuth_span_rad=0.3)
        assert goal_handle.accepted
        seen = []
        start = time.monotonic()
        while time.monotonic() - start < 10.0:
            seen.append(math.degrees(rig.node._camera.pitch_down_rad))
            if any(abs(p - 7.25) <= 0.2 for p in seen):
                break
            time.sleep(0.01)
        assert any(abs(p - 7.25) <= 0.2 for p in seen), seen
        result = rig.get_result(goal_handle)
        rig.wait_until(lambda: len(rig.cleanups) >= 1, 10.0, "cleanup_done が来ない")
    finally:
        rig.close()


def test_lift_still_adds_offset():
    time.sleep(1.0)
    rig = Rig(parameter_overrides=parameters(camera_pitch_offset_deg=12.75))
    try:
        node = rig.node
        command_pitch = math.radians(7.25)
        captured = {"yaw_rad": 0.0, "pitch_down_rad": command_pitch}
        # 偽の分岐を外し、本物の床へ戻す式を直接呼ぶ
        node.use_fakes = False
        node._last_height_m = 0.2
        K, dist, T = node._camera_parameters(captured)
        expected = geometry.camera_T(
            0.2 + node.camera_height_offset_m,
            0.0, command_pitch,
            node.camera_mount_x_m, node.camera_mount_y_m, node.camera_forward_offset_m,
            optical_offset_m=node.camera_optical_offset_m,
            pitch_offset_rad=math.radians(12.75),
        )
        assert np.allclose(T, expected)
        direct = geometry.camera_T(
            0.2 + node.camera_height_offset_m,
            0.0, math.radians(20.0),
            node.camera_mount_x_m, node.camera_mount_y_m, node.camera_forward_offset_m,
            optical_offset_m=node.camera_optical_offset_m,
        )
        assert np.allclose(T, direct)
    finally:
        rig.close()


def test_progress_log():
    time.sleep(1.0)
    rig = Rig()
    try:
        logger = _attach_logger(rig)
        goal_handle = rig.send_goal(azimuth_from_rad=0.0, azimuth_span_rad=0.3)
        assert goal_handle.accepted
        result = rig.get_result(goal_handle)
        rig.wait_until(lambda: any("終わり方" in m for m in logger.messages), 10.0, "終わり方の行が出ない")
        rig.wait_until(lambda: len(rig.cleanups) >= 1, 10.0, "cleanup_done が来ない")
        time.sleep(1.0)
        text = "\n".join(logger.messages)
        for wanted in ("受け付け", "昇降の着き", "向け始め", "着いた", "撮る要求", "静止画の結果", "検出", "組み立てにかかった時間", "終わり方"):
            assert wanted in text, wanted
        assert "t=" in text
        # 金具や盤の位置（座標）の数字は出さない
        assert "2.6" not in text
        progress = [m for m in logger.messages if "依頼の経過" in m]
        _aimed = sum(1 for m in progress if "向け始め" in m)
        _arrived = sum(1 for m in progress if "着いた" in m)
        assert _aimed > 0
        assert _arrived == _aimed
        assert sum(1 for m in progress if "昇降の着き" in m) == 1
        _finish_idx = next(i for i, m in enumerate(logger.messages) if "終わり方" in m)
        assert not any("依頼の経過" in m for m in logger.messages[_finish_idx + 1:])
    finally:
        rig.close()


def test_progress_log_not_arrived():
    time.sleep(1.0)
    rig = Rig(parameter_overrides=parameters(aim_timeout_s=2.0))
    try:
        logger = _attach_logger(rig)
        # 偽のカメラを向けられないようにする
        rig.node._camera.fail_aim = True
        goal_handle = rig.send_goal(azimuth_from_rad=0.0, azimuth_span_rad=0.3)
        assert goal_handle.accepted
        result = rig.get_result(goal_handle)
        rig.wait_until(lambda: len(rig.cleanups) >= 1, 10.0, "cleanup_done が来ない")
        text = "\n".join(logger.messages)
        assert "NOT_ARRIVED" in text
        assert "着かない" in text
    finally:
        rig.close()
    time.sleep(2.0)

    rig2 = Rig(parameter_overrides=parameters())
    try:
        logger2 = _attach_logger(rig2)
        rig2.node._camera.fail = True
        goal2 = rig2.send_goal(azimuth_from_rad=0.0, azimuth_span_rad=0.3)
        assert goal2.accepted
        result2 = rig2.get_result(goal2)
        rig2.wait_until(lambda: len(rig2.cleanups) >= 1, 10.0, "cleanup_done が来ない")
        text2 = "\n".join(logger2.messages)
        assert "静止画の結果 失敗" in text2
        assert "撮り直し" in text2
        assert "reason=no_image" in text2 or "終わり方 reason=no_image" in text2
    finally:
        rig2.close()
