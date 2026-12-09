"""展示用 demo_v2 の HTTP サーバと、読む／認識のスレッド。

詳細設計: `docs/plan/detailed/DetailedDesign-demo2.md` §1・§3。
ROS 2 は読み込まない。何もファイルに書かない。`127.0.0.1` だけで待ち受ける。
"""

from __future__ import annotations

import json
import mimetypes
import threading
import time
import urllib.parse
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import cv2

from ..demo_view import LatestFrame, RateMeter, fit_to_canvas
from .core import load_slides, make_result, resolve_media, to_source_norm

BOUNDARY = "frame"


class FrameHub:
    """最新の JPEG と通し番号を持ち、新しいコマを待つ相手を起こす。"""

    def __init__(self) -> None:
        self._condition = threading.Condition()
        self._seq = 0
        self._jpeg = None
        self._closed = False

    def put(self, seq: int, jpeg: bytes) -> None:
        with self._condition:
            self._seq = int(seq)
            self._jpeg = bytes(jpeg)
            self._condition.notify_all()

    def wait_for(self, after_seq: int, timeout_s: float):
        """`after_seq` より新しいコマを待つ。無ければ `None`。"""
        deadline = time.monotonic() + max(0.0, float(timeout_s))
        with self._condition:
            while self._seq <= after_seq and not self._closed:
                remaining = deadline - time.monotonic()
                if remaining <= 0:
                    return None
                self._condition.wait(remaining)
            if self._closed and self._seq <= after_seq:
                return None
            return self._seq, self._jpeg

    def latest(self):
        with self._condition:
            if self._jpeg is None:
                return None
            return self._seq, self._jpeg

    @property
    def seq(self) -> int:
        with self._condition:
            return self._seq

    def close(self) -> None:
        with self._condition:
            self._closed = True
            self._condition.notify_all()


class DemoApp:
    """映像の道（`FrameHub`）と認識の道（`LatestFrame`）をつなぐ状態。"""

    def __init__(
        self,
        detector=None,
        conf: float = 0.25,
        jpeg_quality: int = 80,
        infer_max_fps: float = 0.0,
        clock=time.monotonic,
    ) -> None:
        self.detector = detector
        self.conf = float(conf)
        self.jpeg_quality = int(jpeg_quality)
        self.infer_max_fps = float(infer_max_fps)
        self._clock = clock
        self.frame_hub = FrameHub()
        self.infer_frames = LatestFrame()
        self.video_meter = RateMeter()
        self.infer_meter = RateMeter()
        self._lock = threading.Lock()
        self._seq = 0
        self._status = "starting"
        self._src_size = None
        self._result = None
        self._infer_ms = None
        self.stop_event = threading.Event()

    # -- 読むスレッドから呼ぶ -------------------------------------------
    def put_frame(self, frame) -> int:
        """1 コマを受け取り、JPEG・認識用の箱・速さの帳面へ入れる。"""
        frame = frame
        src_h, src_w = frame.shape[:2]
        ok, encoded = cv2.imencode(
            ".jpg", frame, [cv2.IMWRITE_JPEG_QUALITY, self.jpeg_quality]
        )
        if not ok:
            raise RuntimeError("failed to encode frame as JPEG")
        with self._lock:
            self._seq += 1
            seq = self._seq
            self._src_size = [int(src_w), int(src_h)]
            if self._status in ("starting", "camera_lost"):
                self._status = "running"
        self.frame_hub.put(seq, encoded.tobytes())
        self.infer_frames.put((seq, frame))
        self.video_meter.tick(self._clock())
        return seq

    def set_status(self, status: str) -> None:
        with self._lock:
            if not self.stop_event.is_set():
                self._status = status

    # -- 認識スレッド ---------------------------------------------------
    def infer_loop(self) -> None:
        last_started = None
        while not self.stop_event.is_set():
            item = self.infer_frames.take(0.1)
            if item is None:
                continue
            seq, frame = item
            if self.infer_max_fps and self.infer_max_fps > 0:
                if last_started is not None:
                    wait_s = 1.0 / self.infer_max_fps - (self._clock() - last_started)
                    if wait_s > 0:
                        self.stop_event.wait(wait_s)
            last_started = self._clock()
            src_h, src_w = frame.shape[:2]
            canvas, scale, pad = fit_to_canvas(frame)
            started = self._clock()
            keypoints, confidences, boxes = self.detector.detect_with_boxes(canvas)
            infer_ms = (self._clock() - started) * 1000.0
            boxes_norm, kpts_norm = to_source_norm(
                boxes, keypoints, scale, pad, src_w, src_h
            )
            result = make_result(
                seq,
                keypoints,
                confidences,
                boxes_norm,
                kpts_norm,
                infer_ms,
                src_w,
                src_h,
                self._clock(),
            )
            with self._lock:
                self._result = result
                self._infer_ms = int(round(infer_ms))
            self.infer_meter.tick(self._clock())

    def start_infer_thread(self) -> threading.Thread:
        thread = threading.Thread(target=self.infer_loop, daemon=True, name="demo2-infer")
        thread.start()
        return thread

    # -- HTTP から読む --------------------------------------------------
    def state_payload(self) -> dict:
        now = self._clock()
        with self._lock:
            status = "ended" if self.stop_event.is_set() else self._status
            result = dict(self._result) if self._result is not None else None
            infer_ms = self._infer_ms
            src_size = list(self._src_size) if self._src_size else None
            frame_seq = self._seq
        if result is not None:
            done_at = result.pop("done_at", now)
            result["age_ms"] = int(round(max(0.0, now - done_at) * 1000.0))
        return {
            "status": status,
            "video_fps": self.video_meter.rate(now),
            "infer_fps": self.infer_meter.rate(now),
            "infer_ms": infer_ms,
            "conf": self.conf,
            "src_size": src_size,
            "frame_seq": frame_seq,
            "result": result,
        }

    def close(self) -> None:
        self.stop_event.set()
        self.infer_frames.close()
        self.frame_hub.close()


def read_loop(app, capture_factory, loop_on_end=False, reopen_delay_s=2.0, fps=0.0):
    """入力からコマを読み続け、コマごとに `app.put_frame` する。

    映像の道は認識を待たない（`put_frame` は認識の終わりを待たない）。
    開けない／読めなくなったら `camera_lost` にして開き直す。
    動画のように終わりがある入力は `loop_on_end` で最初に戻る。
    """
    interval = 1.0 / fps if fps and fps > 0 else 0.0
    while not app.stop_event.is_set():
        try:
            capture = capture_factory()
        except Exception:
            capture = None
        if capture is None or not capture.isOpened():
            app.set_status("camera_lost")
            if capture is not None:
                try:
                    capture.release()
                except Exception:
                    pass
            if app.stop_event.wait(reopen_delay_s):
                break
            continue

        next_at = time.monotonic()
        ended = False
        try:
            while not app.stop_event.is_set():
                ok, frame = capture.read()
                if not ok or frame is None:
                    ended = True
                    break
                app.put_frame(frame)
                if interval:
                    next_at += interval
                    delay = next_at - time.monotonic()
                    if delay > 0:
                        app.stop_event.wait(delay)
                    else:
                        next_at = time.monotonic()
        finally:
            try:
                capture.release()
            except Exception:
                pass
        if app.stop_event.is_set():
            break
        if ended and loop_on_end:
            continue
        app.set_status("camera_lost")
        if app.stop_event.wait(reopen_delay_s):
            break


def _parse_range(header):
    """`Range: bytes=<a>-<b>` を 1 つだけ解釈する。`(start, end_inclusive)`。"""
    text = header.strip()
    if not text.startswith("bytes="):
        raise ValueError("unsupported range unit")
    spec = text[len("bytes=") :].strip()
    if "," in spec:
        raise ValueError("multiple ranges are not supported")
    start_text, _, end_text = spec.partition("-")
    start_text = start_text.strip()
    end_text = end_text.strip()
    if start_text == "":
        if not end_text.isdigit():
            raise ValueError("bad suffix range")
        return ("suffix", int(end_text))
    if not start_text.isdigit():
        raise ValueError("bad range start")
    start = int(start_text)
    if end_text == "":
        return ("from", start)
    if not end_text.isdigit():
        raise ValueError("bad range end")
    end = int(end_text)
    if end < start:
        raise ValueError("range end before start")
    return ("range", start, end)


def _make_handler(app, web_dir: Path, slides_dir: Path):
    web_dir = Path(web_dir)
    slides_dir = Path(slides_dir)

    class Handler(BaseHTTPRequestHandler):
        protocol_version = "HTTP/1.1"

        def log_message(self, format, *args):  # noqa: A002 - 標準の名前
            return

        # -- 共通 -------------------------------------------------------
        def _send(self, code, body=b"", content_type="text/plain; charset=utf-8", extra=None):
            self.send_response(code)
            self.send_header("Content-Type", content_type)
            self.send_header("Content-Length", str(len(body)))
            for key, value in (extra or {}).items():
                self.send_header(key, value)
            self.end_headers()
            if self.command != "HEAD" and body:
                self.wfile.write(body)

        def _method_not_allowed(self):
            self._send(
                405,
                b"method not allowed",
                extra={"Allow": "GET, HEAD"},
            )

        do_POST = _method_not_allowed
        do_PUT = _method_not_allowed
        do_DELETE = _method_not_allowed
        do_PATCH = _method_not_allowed
        do_OPTIONS = _method_not_allowed

        # -- GET / HEAD -------------------------------------------------
        def do_GET(self):
            self._handle()

        def do_HEAD(self):
            self._handle()

        def _handle(self):
            parsed = urllib.parse.urlparse(self.path)
            path = parsed.path
            if path == "/":
                self._serve_web_file("index.html", "text/html; charset=utf-8")
            elif path in ("/app.js", "/style.css"):
                name = path.lstrip("/")
                ctype = "application/javascript; charset=utf-8" if name.endswith(".js") else "text/css; charset=utf-8"
                self._serve_web_file(name, ctype)
            elif path == "/stream.mjpg":
                self._serve_stream()
            elif path == "/api/state":
                body = json.dumps(app.state_payload()).encode("utf-8")
                self._send(200, body, "application/json; charset=utf-8", {"Cache-Control": "no-store"})
            elif path == "/api/slides":
                body = json.dumps(load_slides(slides_dir)).encode("utf-8")
                self._send(200, body, "application/json; charset=utf-8", {"Cache-Control": "no-store"})
            elif path.startswith("/slides/"):
                name = urllib.parse.unquote(path[len("/slides/") :])
                self._serve_slides_file(name)
            else:
                self._send(404, b"not found")

        def _serve_web_file(self, name, content_type):
            candidate = (web_dir / name).resolve()
            try:
                candidate.relative_to(web_dir.resolve())
            except ValueError:
                self._send(404, b"not found")
                return
            if not candidate.is_file():
                self._send(404, b"not found")
                return
            self._send(200, candidate.read_bytes(), content_type, {"Cache-Control": "no-store"})

        def _serve_stream(self):
            if self.command == "HEAD":
                self.send_response(200)
                self.send_header("Content-Type", f"multipart/x-mixed-replace; boundary={BOUNDARY}")
                self.send_header("Cache-Control", "no-store")
                self.end_headers()
                return
            self.send_response(200)
            self.send_header("Content-Type", f"multipart/x-mixed-replace; boundary={BOUNDARY}")
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            last = 0
            try:
                while not app.stop_event.is_set():
                    item = app.frame_hub.wait_for(last, 1.0)
                    if item is None:
                        continue
                    seq, jpeg = item
                    last = seq
                    self.wfile.write(f"--{BOUNDARY}\r\n".encode("ascii"))
                    self.wfile.write(b"Content-Type: image/jpeg\r\n")
                    self.wfile.write(f"Content-Length: {len(jpeg)}\r\n\r\n".encode("ascii"))
                    self.wfile.write(jpeg)
                    self.wfile.write(b"\r\n")
                    self.wfile.flush()
            except (BrokenPipeError, ConnectionResetError, ConnectionAbortedError):
                return

        def _serve_slides_file(self, name):
            resolved = resolve_media(slides_dir, name)
            if resolved is None:
                self._send(404, b"not found")
                return
            data = resolved.read_bytes()
            size = len(data)
            content_type = mimetypes.guess_type(resolved.name)[0] or "application/octet-stream"
            range_header = self.headers.get("Range")
            if range_header:
                try:
                    parsed_range = _parse_range(range_header)
                except ValueError:
                    self._send(416, b"range not satisfiable", extra={"Content-Range": f"bytes */{size}"})
                    return
                if parsed_range[0] == "suffix":
                    count = parsed_range[1]
                    if count <= 0:
                        self._send(416, b"range not satisfiable", extra={"Content-Range": f"bytes */{size}"})
                        return
                    start = max(0, size - count)
                    end = size - 1
                elif parsed_range[0] == "from":
                    start = parsed_range[1]
                    end = size - 1
                else:
                    start, end = parsed_range[1], parsed_range[2]
                if start >= size or end < start:
                    self._send(416, b"range not satisfiable", extra={"Content-Range": f"bytes */{size}"})
                    return
                end = min(end, size - 1)
                body = data[start : end + 1]
                self.send_response(206)
                self.send_header("Content-Type", content_type)
                self.send_header("Content-Length", str(len(body)))
                self.send_header("Content-Range", f"bytes {start}-{end}/{size}")
                self.send_header("Accept-Ranges", "bytes")
                self.end_headers()
                if self.command != "HEAD":
                    self.wfile.write(body)
                return
            self._send(
                200,
                data,
                content_type,
                {"Accept-Ranges": "bytes"},
            )

    return Handler


def make_server(app, web_dir, slides_dir, port: int = 8765) -> ThreadingHTTPServer:
    """`127.0.0.1` だけに待ち受ける HTTP サーバを作る。"""
    server = ThreadingHTTPServer(("127.0.0.1", int(port)), _make_handler(app, web_dir, slides_dir))
    server.daemon_threads = True
    return server
