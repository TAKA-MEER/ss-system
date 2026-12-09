"""demo_v2 の純関数の試験（学習済みモデルは使わない）。"""

from __future__ import annotations

import json

import numpy as np
import pytest

from ss_locator.demo_view import fit_to_canvas
from ss_locator.demo2 import core


def _roundtrip(src_w, src_h):
    frame = np.zeros((src_h, src_w, 3), dtype=np.uint8)
    canvas, scale, pad = fit_to_canvas(frame)
    assert canvas.shape == (720, 1280, 3)
    # 元のコマの割合 (0.25, 0.4) に対応するキャンバス上の点。
    cx = pad[0] + 0.25 * src_w * scale
    cy = pad[1] + 0.4 * src_h * scale
    boxes = np.array([[cx, cy, cx + 10 * scale, cy + 20 * scale]], dtype=np.float32)
    kpts = np.full((1, 4, 2), [cx, cy], dtype=np.float32)
    boxes_norm, kpts_norm = core.to_source_norm(boxes, kpts, scale, pad, src_w, src_h)
    assert boxes_norm[0, 0] == pytest.approx(0.25, abs=0.002)
    assert boxes_norm[0, 1] == pytest.approx(0.4, abs=0.002)
    assert kpts_norm[0, 0, 0] == pytest.approx(0.25, abs=0.002)
    assert kpts_norm[0, 0, 1] == pytest.approx(0.4, abs=0.002)


def test_to_source_norm_roundtrip() -> None:
    _roundtrip(640, 480)
    _roundtrip(1920, 1080)
    _roundtrip(480, 640)  # 縦長


def test_make_result_is_json() -> None:
    empty = core.make_result(
        3,
        np.zeros((0, 4, 2), np.float32),
        np.zeros((0,), np.float32),
        np.zeros((0, 4), np.float32),
        np.zeros((0, 4, 2), np.float32),
        12,
        640,
        480,
        100.0,
    )
    assert empty["lugs"] == []
    json.dumps(empty)

    result = core.make_result(
        4,
        np.zeros((1, 4, 2), np.float32),
        np.array([0.91], np.float32),
        np.array([[0.1, 0.2, 0.3, 0.4]], np.float32),
        np.array([[[0.1, 0.4], [0.2, 0.3], [0.15, 0.3], [0.25, 0.3]]], np.float32),
        231,
        640,
        480,
        100.0,
    )
    dumped = json.loads(json.dumps(result))
    assert dumped["lugs"][0]["conf"] == pytest.approx(0.91)
    assert dumped["lugs"][0]["box"] == pytest.approx([0.1, 0.2, 0.3, 0.4])
    assert len(dumped["lugs"][0]["kpts"]) == 4


def _write_slides(folder, text):
    folder.mkdir(parents=True, exist_ok=True)
    (folder / "slides.yaml").write_text(text, encoding="utf-8")


def test_load_slides_skips_bad(tmp_path) -> None:
    folder = tmp_path / "slides"
    _write_slides(
        folder,
        """
interval_s: 8
slides:
  - media: pic.jpg
    title: 画像
    text: 文
  - media: clip.mp4
    title: 動画
    text: 文
  - title: 文だけ
    text: 文字だけ
  - media: missing.jpg
    title: 無い
  - media: note.txt
    title: 知らない拡張子
  - media: ../x.jpg
    title: 外
  - media: /abs/x.jpg
    title: 絶対
""",
    )
    (folder / "pic.jpg").write_bytes(b"x")
    (folder / "clip.mp4").write_bytes(b"x")
    data = core.load_slides(folder)
    titles = [s["title"] for s in data["slides"]]
    assert titles == ["画像", "動画", "文だけ"]
    assert len(data["warnings"]) == 4
    assert data["slides"][0]["seconds"] == pytest.approx(8.0)
    assert data["slides"][1]["seconds"] is None
    assert data["slides"][2]["seconds"] == pytest.approx(8.0)
    assert data["slides"][1]["is_video"] is True


def test_load_slides_missing_and_broken(tmp_path) -> None:
    missing = core.load_slides(tmp_path / "nope")
    assert missing["slides"] == [] and missing["warnings"]

    folder = tmp_path / "broken"
    _write_slides(folder, "slides: [unclosed\n")
    broken = core.load_slides(folder)
    assert broken["slides"] == [] and broken["warnings"]


def test_resolve_media_stays_inside(tmp_path) -> None:
    folder = tmp_path / "slides"
    folder.mkdir()
    (folder / "ok.jpg").write_bytes(b"x")
    (tmp_path / "outside.jpg").write_bytes(b"x")
    assert core.resolve_media(folder, "ok.jpg") == folder / "ok.jpg"
    assert core.resolve_media(folder, "../outside.jpg") is None
    assert core.resolve_media(folder, "..\\outside.jpg") is None
    assert core.resolve_media(folder, "/abs/ok.jpg") is None
    assert core.resolve_media(folder, "sub/ok.jpg") is None
    assert core.resolve_media(folder, "..%2foutside.jpg") is None
    assert core.resolve_media(folder, "missing.jpg") is None
    assert core.resolve_media(folder, "note.txt") is None
    (folder / "note.txt").write_bytes(b"x")
    assert core.resolve_media(folder, "note.txt") is None


def test_browser_command(monkeypatch) -> None:
    monkeypatch.setattr(core, "_FALLBACK_EDGE", core.Path("Z:/no-such/msedge.exe"))
    url = "http://127.0.0.1:8765/"
    only = lambda name, table: (lambda n: table.get(n))  # noqa: E731

    win = core.browser_command(url, "win32", only("msedge", {"msedge": "C:/edge/msedge.exe"}), user_data_dir="C:/profile")
    assert win[0].endswith("msedge.exe") and "--kiosk" in win and url in win
    assert "--user-data-dir=C:/profile" in win

    linux = core.browser_command(
        url, "linux", only("chromium", {"chromium": "/usr/bin/chromium"})
    )
    assert linux[0] == "/usr/bin/chromium"
    assert f"--app={url}" in linux
    assert "--user-data-dir=/tmp/profile" in core.browser_command(
        url, "linux", only("chromium", {"chromium": "/usr/bin/chromium"}), user_data_dir="/tmp/profile"
    )

    firefox = core.browser_command(
        url, "linux", only("firefox", {"firefox": "/usr/bin/firefox"})
    )
    assert firefox == ["/usr/bin/firefox", "--kiosk", url]

    assert core.browser_command(url, "linux", lambda n: None) is None
    assert core.browser_command(url, "win32", lambda n: None) is None
