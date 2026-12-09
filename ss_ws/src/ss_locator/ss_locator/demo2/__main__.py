"""展示用 demo_v2 の入口（`python -m ss_locator.demo2`）。

詳細設計: `docs/plan/detailed/DetailedDesign-demo2.md` §1・§6。
ROS 2 は読み込まない（`locator.yaml` はファイルの場所から求める）。
"""

from __future__ import annotations

import argparse
import os
import shutil
import subprocess
import sys
import threading
from pathlib import Path

import cv2
import yaml

from ..detector import Detector
from .core import browser_command
from .server import DemoApp, make_server, read_loop


def _repo_root() -> Path:
    here = Path(__file__).resolve()
    for parent in here.parents:
        if (parent / "ss_ws" / "src" / "ss_locator" / "config" / "locator.yaml").is_file():
            return parent
    # 発見できないときは、このファイルから数えたリポジトリ直下。
    return here.parents[5]


def _locator_yaml() -> Path:
    # ソース配置（src/ss_locator/config）と colcon の install 配置
    # （share/ss_locator/config）の両方から見つける。
    here = Path(__file__).resolve()
    for parent in here.parents:
        for candidate in (
            parent / "config" / "locator.yaml",
            parent / "share" / "ss_locator" / "config" / "locator.yaml",
            parent / "ss_ws" / "src" / "ss_locator" / "config" / "locator.yaml",
        ):
            if candidate.is_file():
                return candidate
    # 見つからなければ、ソース配置の相対位置を返す（エラーは呼ぶ側で出す）。
    return here.parent.parent.parent / "config" / "locator.yaml"


def load_defaults(yaml_path=None) -> dict:
    """このファイルの場所から `locator.yaml` の既定値を読む。"""
    path = Path(yaml_path) if yaml_path is not None else _locator_yaml()
    data = yaml.safe_load(path.read_text(encoding="utf-8"))
    params = data["locator_node"]["ros__parameters"]
    return {
        name: params[name]
        for name in ("model_file", "model_sha256", "detect_imgsz", "detect_conf")
    }


def _parse_cam_size(text):
    width_text, sep, height_text = str(text).lower().partition("x")
    if not sep:
        raise argparse.ArgumentTypeError(f"bad --cam-size: {text!r} (expected e.g. 1280x720)")
    return int(width_text), int(height_text)


def parse_args(argv=None):
    parser = argparse.ArgumentParser(prog="ss_locator.demo2")
    parser.add_argument("--source", default="usb:0")
    parser.add_argument("--conf", type=float, default=None)
    parser.add_argument("--model", default=None)
    parser.add_argument("--slides", default=None)
    parser.add_argument("--port", type=int, default=8765)
    parser.add_argument("--infer-max-fps", type=float, default=0.0)
    parser.add_argument("--threads", type=int, default=None)
    parser.add_argument("--cam-size", type=_parse_cam_size, default=(1280, 720))
    parser.add_argument("--cam-fps", type=float, default=30.0)
    parser.add_argument("--jpeg-quality", type=int, default=80)
    parser.add_argument("--kiosk", action="store_true")
    return parser.parse_args(argv)


def _resolve_model(model_arg, defaults) -> Path:
    if model_arg:
        path = Path(model_arg)
        if path.is_absolute():
            return path
        if path.is_file():
            return path
        return _repo_root() / path
    return _repo_root() / str(defaults["model_file"])


def _usb_factory(index, cam_size, cam_fps):
    def factory():
        if sys.platform.startswith("win"):
            capture = cv2.VideoCapture(index, cv2.CAP_DSHOW)
        else:
            capture = cv2.VideoCapture(index)
        if cam_size:
            capture.set(cv2.CAP_PROP_FRAME_WIDTH, cam_size[0])
            capture.set(cv2.CAP_PROP_FRAME_HEIGHT, cam_size[1])
        if cam_fps and cam_fps > 0:
            capture.set(cv2.CAP_PROP_FPS, cam_fps)
        return capture

    return factory


def _file_factory(path):
    def factory():
        return cv2.VideoCapture(str(path))

    return factory


def _browser_profile_dir() -> str:
    # 専用プロフィールで開かないと --kiosk が無視されるブラウザがある。
    # リポジトリの外（ブラウザが書く場所）に置く。
    if sys.platform.startswith("win"):
        base = os.environ.get("LOCALAPPDATA") or str(Path.home() / "AppData" / "Local")
        return str(Path(base) / "ss-demo2-browser")
    return str(Path.home() / ".cache" / "ss-demo2-browser")


def serve(detector, args, defaults) -> int:
    """検出器・入力・HTTP を起こして Ctrl+C まで待ち受ける。"""
    repo_root = _repo_root()
    slides_dir = Path(args.slides) if args.slides else repo_root / "demo2" / "slides"
    web_dir = Path(__file__).resolve().parent / "web"

    app = DemoApp(
        detector=detector,
        conf=float(detector.conf),
        jpeg_quality=args.jpeg_quality,
        infer_max_fps=args.infer_max_fps,
    )
    server = make_server(app, web_dir, slides_dir, port=args.port)
    port = server.server_address[1]
    url = f"http://127.0.0.1:{port}/"

    if str(args.source).startswith("usb:"):
        try:
            index = int(str(args.source).split(":", 1)[1])
        except ValueError:
            server.server_close()
            raise SystemExit(f"bad --source: {args.source!r} (expected usb:<N>)")
        factory = _usb_factory(index, args.cam_size, args.cam_fps)
        loop_on_end = False
        read_fps = 0.0
    else:
        factory = _file_factory(args.source)
        loop_on_end = True
        opened = factory()
        fps = opened.get(cv2.CAP_PROP_FPS) if opened is not None else 0.0
        opened.release()
        read_fps = fps if fps and fps > 0 else 0.0

    infer_thread = app.start_infer_thread()
    read_thread = threading.Thread(
        target=lambda: read_loop(app, factory, loop_on_end=loop_on_end, reopen_delay_s=2.0, fps=read_fps),
        daemon=True,
        name="demo2-read",
    )
    http_thread = threading.Thread(target=server.serve_forever, daemon=True, name="demo2-http")

    read_thread.start()
    http_thread.start()

    print(url, flush=True)
    if args.kiosk:
        command = browser_command(url, sys.platform, shutil.which, _browser_profile_dir())
        if command is not None:
            subprocess.Popen(command)
        else:
            print(f"ブラウザが見つかりません。{url} を開いてください。", flush=True)

    try:
        while not app.stop_event.is_set():
            if app.stop_event.wait(0.2):
                break
    except KeyboardInterrupt:
        pass
    finally:
        app.close()
        server.shutdown()
        server.server_close()
        read_thread.join(timeout=2.0)
        infer_thread.join(timeout=2.0)
        http_thread.join(timeout=2.0)
    return 0


def main(argv=None) -> int:
    args = parse_args(argv)
    defaults = load_defaults()
    conf = float(args.conf if args.conf is not None else defaults["detect_conf"])
    model_file = _resolve_model(args.model, defaults)

    threads = args.threads if args.threads is not None else max(1, (os.cpu_count() or 2) - 1)
    try:
        import torch

        torch.set_num_threads(max(1, int(threads)))
    except Exception:
        pass

    detector = Detector(
        model_file, defaults["model_sha256"], defaults["detect_imgsz"], conf
    )
    return serve(detector, args, defaults)


if __name__ == "__main__":
    sys.exit(main())
