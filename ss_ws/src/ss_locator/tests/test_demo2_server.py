"""demo_v2 のサーバとつなぐ層の試験。

偽の検出器とメモリの中のコマで回す。学習済みモデルは使わない。
時間には頼らない（待つのは条件が満たされるまで・上限つきだけ）。
HTTP は `port=0` で本当に立てて `urllib` / `http.client` で叩く。
"""

from __future__ import annotations

import http.client
import json
import os
import subprocess
import sys
import threading
import time
import urllib.error
import urllib.request
from pathlib import Path

import numpy as np
import pytest

from ss_locator.demo2 import __main__ as demo2_main
from ss_locator.demo2.server import DemoApp, FrameHub, make_server, read_loop

TIMEOUT_S = 10.0


def _marked(value, w=320, h=240):
    return np.full((h, w, 3), int(value) % 256, dtype=np.uint8)


def _empty():
    return (
        np.zeros((0, 4, 2), np.float32),
        np.zeros((0,), np.float32),
        np.zeros((0, 4), np.float32),
    )


def _wait_until(cond, timeout_s=TIMEOUT_S):
    deadline = time.monotonic() + timeout_s
    while time.monotonic() < deadline:
        if cond():
            return True
        time.sleep(0.005)
    return cond()


class _BlockingDetector:
    """最初の呼び出しで止まり、解放されるまで返す。"""

    def __init__(self):
        self.entered = threading.Event()
        self.release = threading.Event()
        self.seen = []
        self.calls = 0
        self._lock = threading.Lock()

    def detect_with_boxes(self, image):
        with self._lock:
            self.calls += 1
            call = self.calls
            # キャンバス中央の画素で、どのコマか分かる。
            self.seen.append(int(image[image.shape[0] // 2, image.shape[1] // 2, 0]))
        if call == 1:
            self.entered.set()
            self.release.wait(TIMEOUT_S)
        return _empty()


class _QueueCapture:
    """テスト側がコマを足すキューを読む偽キャプチャ。"""

    def __init__(self, queue):
        self.queue = queue
        self._closed = False

    def isOpened(self):
        return not self._closed

    def read(self):
        deadline = time.monotonic() + TIMEOUT_S
        while not self._closed and time.monotonic() < deadline:
            with self.queue["cond"]:
                if self.queue["items"]:
                    return True, self.queue["items"].pop(0)
                self.queue["cond"].wait(0.05)
        return False, None

    def release(self):
        self._closed = True
        with self.queue["cond"]:
            self.queue["cond"].notify_all()


def _new_queue():
    return {"cond": threading.Condition(), "items": []}


def _push(queue, frame):
    with queue["cond"]:
        queue["items"].append(frame)
        queue["cond"].notify_all()


def test_frame_hub_latest_and_wait() -> None:
    hub = FrameHub()
    assert hub.latest() is None
    hub.put(1, b"a")
    hub.put(3, b"c")
    assert hub.latest() == (3, b"c")
    assert hub.wait_for(1, 0.1) == (3, b"c")
    hub.close()
    assert hub.wait_for(99, 0.1) is None


def test_video_gets_every_frame() -> None:
    """認識が遅くても映像は全コマ届き、検出器の呼び出しはそれより少ない。"""
    queue = _new_queue()
    detector = _BlockingDetector()
    app = DemoApp(detector=detector, conf=0.25)
    infer_thread = app.start_infer_thread()
    read_thread = threading.Thread(
        target=lambda: read_loop(app, lambda: _QueueCapture(queue), loop_on_end=False, reopen_delay_s=0.05),
        daemon=True,
    )
    read_thread.start()
    try:
        _push(queue, _marked(10))
        assert detector.entered.wait(TIMEOUT_S), "detector was not called"
        # 認識が止まっている間に残りを全部入れる。
        for value in range(11, 20):
            _push(queue, _marked(value))
        assert _wait_until(lambda: app.frame_hub.seq == 10), app.frame_hub.seq
        assert detector.calls == 1
        detector.release.set()
        # 解放後は最新のコマ（最後）だけが次に推定される。
        assert _wait_until(lambda: detector.calls >= 2)
        assert detector.seen[-1] == 19
        assert detector.calls < 10
    finally:
        detector.release.set()
        app.close()
        read_thread.join(timeout=TIMEOUT_S)
        infer_thread.join(timeout=TIMEOUT_S)


def test_infer_takes_newest() -> None:
    """認識は、たまったコマの中で最新のコマだけを見る。"""
    detector = _BlockingDetector()
    app = DemoApp(detector=detector, conf=0.25)
    try:
        for value in (1, 2, 3, 4, 5):
            app.put_frame(_marked(value))
        infer_thread = app.start_infer_thread()
        try:
            assert detector.entered.wait(TIMEOUT_S)
            assert detector.seen == [5]
            app.put_frame(_marked(6))
            app.put_frame(_marked(7))
            detector.release.set()
            assert _wait_until(lambda: detector.calls >= 2)
            assert detector.seen[-1] == 7
        finally:
            detector.release.set()
            app.close()
            infer_thread.join(timeout=TIMEOUT_S)
    finally:
        app.close()


def _fixed_detector(kpts, confs, boxes):
    class Detector:
        def detect_with_boxes(self, image):
            return (
                np.asarray(kpts, np.float32),
                np.asarray(confs, np.float32),
                np.asarray(boxes, np.float32),
            )

    return Detector()


@pytest.fixture()
def http_env(tmp_path):
    slides = tmp_path / "slides"
    slides.mkdir()
    (slides / "pic.jpg").write_bytes(b"\xff\xd8fake")
    (slides / "clip.mp4").write_bytes(bytes(range(256)) * 2)
    (slides / "slides.yaml").write_text(
        "interval_s: 8\nslides:\n  - media: pic.jpg\n    title: 見本\n    text: 文\n",
        encoding="utf-8",
    )
    (tmp_path / "outside.jpg").write_bytes(b"secret")
    web = Path(demo2_main.__file__).resolve().parent / "web"
    app = DemoApp(detector=_fixed_detector([], [], []), conf=0.25)
    server = make_server(app, web, slides, port=0)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    port = server.server_address[1]
    yield {"app": app, "server": server, "thread": thread, "port": port, "slides": slides, "root": tmp_path}
    app.close()
    server.shutdown()
    server.server_close()
    thread.join(timeout=TIMEOUT_S)


def _get(port, path, method="GET", headers=None):
    conn = http.client.HTTPConnection("127.0.0.1", port, timeout=TIMEOUT_S)
    try:
        conn.request(method, path, headers=headers or {})
        resp = conn.getresponse()
        body = resp.read()
        return resp.status, dict(resp.getheaders()), body
    finally:
        conn.close()


def test_http_state_and_slides(http_env) -> None:
    port = http_env["port"]
    status, headers, body = _get(port, "/api/state")
    assert status == 200
    assert headers.get("Cache-Control") == "no-store"
    state = json.loads(body)
    for key in ("status", "video_fps", "infer_fps", "infer_ms", "conf", "src_size", "frame_seq", "result"):
        assert key in state, key

    status, _, body = _get(port, "/api/slides")
    assert status == 200
    data = json.loads(body)
    assert data["slides"][0]["title"] == "見本"

    status, _, body = _get(port, "/")
    assert status == 200
    assert b"<html" in body.lower() or b"<!doctype" in body.lower()

    status, _, _ = _get(port, "/api/state", method="POST")
    assert status == 405


def test_http_slides_no_escape(http_env) -> None:
    port = http_env["port"]
    for path in (
        "/slides/../outside.jpg",
        "/slides/%2e%2e/outside.jpg",
        "/slides/%2e%2e%2foutside.jpg",
        "/slides/..%2foutside.jpg",
        "/slides/missing.jpg",
    ):
        status, _, body = _get(port, path)
        assert status == 404, path
        assert b"secret" not in body

    status, headers, body = _get(port, "/slides/clip.mp4", headers={"Range": "bytes=10-19"})
    assert status == 206
    assert len(body) == 10
    assert body == bytes(range(10, 20))
    assert headers.get("Content-Range") == "bytes 10-19/512"


def test_http_stream_sends_jpeg(http_env) -> None:
    port = http_env["port"]
    http_env["app"].put_frame(_marked(42, 640, 480))
    conn = http.client.HTTPConnection("127.0.0.1", port, timeout=TIMEOUT_S)
    try:
        conn.request("GET", "/stream.mjpg")
        resp = conn.getresponse()
        assert resp.status == 200
        assert "multipart/x-mixed-replace" in (resp.getheader("Content-Type") or "")
        chunk = b""
        deadline = time.monotonic() + TIMEOUT_S
        while b"\xff\xd8" not in chunk and time.monotonic() < deadline:
            chunk += resp.read1(8192) if hasattr(resp, "read1") else resp.read(8192)
        assert b"--frame" in chunk
        assert b"\xff\xd8" in chunk
    finally:
        conn.close()


def test_result_in_source_coords(http_env) -> None:
    """640×480 のコマでキャンバスの決まった点を返すと、割合に戻る。"""
    # 640x480 -> 1280x720 キャンバス: scale=1.5, pad=(160, 0)
    cx = 160 + 0.25 * 640 * 1.5
    cy = 0 + 0.4 * 480 * 1.5
    boxes = [[cx, cy, cx + 15, cy + 30]]
    kpts = [[[cx, cy], [cx, cy], [cx, cy], [cx, cy]]]
    app = http_env["app"]
    app.detector = _fixed_detector(kpts, [0.9], boxes)
    infer_thread = app.start_infer_thread()
    try:
        app.put_frame(np.zeros((480, 640, 3), dtype=np.uint8))
        assert _wait_until(lambda: app.state_payload()["result"] is not None)
        _, _, body = _get(http_env["port"], "/api/state")
        state = json.loads(body)
        result = state["result"]
        assert result["seq"] == 1
        assert "age_ms" in result
        lug = result["lugs"][0]
        assert lug["kpts"][0] == pytest.approx([0.25, 0.4], abs=0.002)
        assert lug["box"][0] == pytest.approx(0.25, abs=0.002)
        assert lug["box"][1] == pytest.approx(0.4, abs=0.002)
        assert state["src_size"] == [640, 480]
    finally:
        app.close()
        infer_thread.join(timeout=TIMEOUT_S)


def test_conf_reaches_detector(monkeypatch) -> None:
    instances = []
    captured = {}

    class FakeDetector:
        def __init__(self, model_file, model_sha256, imgsz, conf):
            self.conf = conf
            instances.append(self)

        def detect_with_boxes(self, image):
            return _empty()

    def fake_serve(detector, args, defaults):
        captured["detector"] = detector
        captured["defaults"] = defaults
        return 0

    monkeypatch.setattr(demo2_main, "Detector", FakeDetector)
    monkeypatch.setattr(demo2_main, "serve", fake_serve)

    assert demo2_main.main(["--source", "usb:0", "--conf", "0.6"]) == 0
    assert instances[-1].conf == pytest.approx(0.6)
    assert captured["detector"] is instances[-1]

    assert demo2_main.main(["--source", "usb:0"]) == 0
    assert instances[-1].conf == pytest.approx(demo2_main.load_defaults()["detect_conf"])


def test_no_ros_import() -> None:
    src = Path(__file__).resolve().parents[1]
    env = dict(os.environ)
    env["PYTHONPATH"] = str(src) + (os.pathsep + env["PYTHONPATH"] if env.get("PYTHONPATH") else "")
    code = (
        "import sys\n"
        "import ss_locator.demo2.server\n"
        "import ss_locator.demo2.core\n"
        "import ss_locator.demo2.__main__\n"
        "bad=[m for m in ('rclpy','ament_index_python') if m in sys.modules]\n"
        "print('BAD:'+','.join(bad) if bad else 'OK')\n"
    )
    proc = subprocess.run(
        [sys.executable, "-c", code], capture_output=True, text=True, env=env, timeout=60
    )
    assert proc.returncode == 0, proc.stderr
    assert proc.stdout.strip().endswith("OK"), proc.stdout


def test_demo2_ps1_has_utf8_bom() -> None:
    repo = Path(__file__).resolve().parents[4]
    data = (repo / "scripts" / "demo2.ps1").read_bytes()
    assert data[:3] == b"\xef\xbb\xbf"


def test_writes_no_files(tmp_path, monkeypatch) -> None:
    work = tmp_path / "work"
    work.mkdir()
    monkeypatch.chdir(work)
    queue = _new_queue()
    app = DemoApp(detector=_fixed_detector([], [], []), conf=0.25)
    infer_thread = app.start_infer_thread()
    read_thread = threading.Thread(
        target=lambda: read_loop(app, lambda: _QueueCapture(queue), loop_on_end=False, reopen_delay_s=0.05),
        daemon=True,
    )
    before = {p for p in work.rglob("*")}
    read_thread.start()
    try:
        for value in range(12, 17):
            _push(queue, _marked(value))
        assert _wait_until(lambda: app.frame_hub.seq == 5)
        assert _wait_until(lambda: app.state_payload()["result"] is not None)
    finally:
        app.close()
        read_thread.join(timeout=TIMEOUT_S)
        infer_thread.join(timeout=TIMEOUT_S)
    assert {p for p in work.rglob("*")} == before


# --- 受け入れ検査で足した呼び出し側の試験 (a〜f) -------------------------


def test_server_binds_loopback(http_env) -> None:  # a
    assert http_env["server"].server_address[0] == "127.0.0.1"


class _FiniteCapture:
    def __init__(self, frames):
        self._frames = list(frames)

    def isOpened(self):
        return True

    def read(self):
        if self._frames:
            return True, self._frames.pop(0)
        return False, None

    def release(self):
        pass


def _run_read_loop(loop_on_end):
    app = DemoApp(detector=_fixed_detector([], [], []), conf=0.25)
    opens = []
    statuses = []
    orig_set_status = app.set_status

    def recording(status):
        statuses.append(status)
        orig_set_status(status)

    app.set_status = recording

    def factory():
        opens.append(1)
        return _FiniteCapture([_marked(1), _marked(2)])

    thread = threading.Thread(
        target=lambda: read_loop(app, factory, loop_on_end=loop_on_end, reopen_delay_s=0.05),
        daemon=True,
    )
    thread.start()
    return app, opens, statuses, thread


def test_read_loop_repeats_when_loop_on_end() -> None:  # b
    app, opens, statuses, thread = _run_read_loop(loop_on_end=True)
    try:
        assert _wait_until(lambda: len(opens) >= 3)
        assert app.frame_hub.seq >= 4
        assert "camera_lost" not in statuses
    finally:
        app.close()
        thread.join(timeout=TIMEOUT_S)

    app, opens, statuses, thread = _run_read_loop(loop_on_end=False)
    try:
        assert _wait_until(lambda: "camera_lost" in statuses)
    finally:
        app.close()
        thread.join(timeout=TIMEOUT_S)


class _FakeClock:
    def __init__(self, now=100.0):
        self.now = float(now)

    def __call__(self):
        return self.now

    def advance(self, seconds):
        self.now += float(seconds)


class _FakeStop:
    def __init__(self, clock):
        self.clock = clock
        self.waits = []
        self._set = False

    def is_set(self):
        return self._set

    def set(self):
        self._set = True

    def wait(self, timeout=None):
        self.waits.append(float(timeout or 0.0))
        self.clock.advance(timeout or 0.0)
        return self._set


def test_infer_max_fps_waits() -> None:  # c
    clock = _FakeClock()
    call_times = []

    class AdvancingDetector:
        def detect_with_boxes(self, image):
            call_times.append(clock.now)
            clock.advance(0.1)
            return _empty()

    app = DemoApp(detector=AdvancingDetector(), conf=0.25, infer_max_fps=2.0, clock=clock)
    fake_stop = _FakeStop(clock)
    app.stop_event = fake_stop
    app.put_frame(_marked(1))
    thread = app.start_infer_thread()
    try:
        # 最初のコマは即、2 番目は 0.5 秒の間隔が開くまで待つ（実時間で待たない）。
        assert _wait_until(lambda: len(call_times) >= 1)
        app.put_frame(_marked(2))
        assert _wait_until(lambda: len(call_times) >= 2)
        assert fake_stop.waits, "infer_max_fps の待ちがなかった"
        assert fake_stop.waits[0] == pytest.approx(0.4, abs=0.05)
        assert call_times[1] - call_times[0] == pytest.approx(0.5, abs=0.05)
    finally:
        fake_stop.set()
        app.infer_frames.close()
        thread.join(timeout=TIMEOUT_S)


def test_state_age_ms_uses_clock() -> None:  # d
    clock = _FakeClock()
    app = DemoApp(detector=_fixed_detector([], [], []), conf=0.25, clock=clock)
    thread = app.start_infer_thread()
    try:
        app.put_frame(_marked(3))
        assert _wait_until(lambda: app.state_payload()["result"] is not None)
        clock.advance(1.2)
        result = app.state_payload()["result"]
        assert result["age_ms"] == pytest.approx(1200, abs=1)
    finally:
        app.close()
        thread.join(timeout=TIMEOUT_S)


def test_serve_conf_reaches_state(monkeypatch) -> None:  # e
    captured = {}

    class FakeDetector:
        def __init__(self, model_file, model_sha256, imgsz, conf):
            self.conf = conf

        def detect_with_boxes(self, image):
            return _empty()

    orig_make_server = demo2_main.make_server

    def wrapping_make_server(app, web_dir, slides_dir, port=8765):
        server = orig_make_server(app, web_dir, slides_dir, port=port)
        captured["app"] = app
        captured["server"] = server
        return server

    monkeypatch.setattr(demo2_main, "Detector", FakeDetector)
    monkeypatch.setattr(demo2_main, "make_server", wrapping_make_server)
    errors = []

    def run_main():
        try:
            demo2_main.main(["--source", "no-such-video.mp4", "--conf", "0.6", "--port", "0"])
        except BaseException as exc:  # noqa: BLE001 - テスト側で出す
            errors.append(exc)

    thread = threading.Thread(target=run_main, daemon=True)
    thread.start()
    try:
        assert _wait_until(lambda: "server" in captured)
        port = captured["server"].server_address[1]

        def conf_of_state():
            try:
                _, _, body = _get(port, "/api/state")
                return json.loads(body).get("conf")
            except Exception:
                return None

        assert _wait_until(lambda: conf_of_state() == pytest.approx(0.6))
    finally:
        if "app" in captured:
            captured["app"].stop_event.set()
        thread.join(timeout=TIMEOUT_S)
    assert not errors, errors


def test_usb_factory_uses_dshow_on_windows(monkeypatch) -> None:  # f
    calls = []

    class FakeCapture:
        def set(self, *args):
            return True

        def get(self, *args):
            return 0.0

        def release(self):
            pass

        def isOpened(self):
            return True

    def fake_video_capture(*args):
        calls.append(args)
        return FakeCapture()

    import cv2 as cv2_module

    monkeypatch.setattr(cv2_module, "VideoCapture", fake_video_capture)
    factory = demo2_main._usb_factory(0, (1280, 720), 30.0)

    monkeypatch.setattr(demo2_main.sys, "platform", "win32")
    factory()
    assert calls[-1] == (0, cv2_module.CAP_DSHOW)

    monkeypatch.setattr(demo2_main.sys, "platform", "linux")
    factory()
    assert calls[-1] == (0,)
