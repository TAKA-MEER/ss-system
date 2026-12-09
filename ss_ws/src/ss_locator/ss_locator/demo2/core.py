"""展示用 demo_v2 の純関数（ROS 2 を読み込まない）。

詳細設計: `docs/plan/detailed/DetailedDesign-demo2.md` §2・§4・§6.2。
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
import yaml

IMAGE_SUFFIXES = {".jpg", ".jpeg", ".png", ".webp", ".gif"}
VIDEO_SUFFIXES = {".mp4", ".webm"}
MEDIA_SUFFIXES = IMAGE_SUFFIXES | VIDEO_SUFFIXES

_FALLBACK_EDGE = Path(
    r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"
)


def to_source_norm(boxes, keypoints, scale, pad, src_w, src_h):
    """1280×720 キャンバス上の座標を、元のコマの 0〜1 の割合に戻す。"""
    pad_x, pad_y = pad
    boxes_arr = np.asarray(boxes, dtype=np.float64).reshape(-1, 4)
    kpts_arr = np.asarray(keypoints, dtype=np.float64).reshape(-1, 4, 2)
    if boxes_arr.size:
        boxes_arr = boxes_arr.copy()
        boxes_arr[:, 0] = ((boxes_arr[:, 0] - pad_x) / scale) / src_w
        boxes_arr[:, 2] = ((boxes_arr[:, 2] - pad_x) / scale) / src_w
        boxes_arr[:, 1] = ((boxes_arr[:, 1] - pad_y) / scale) / src_h
        boxes_arr[:, 3] = ((boxes_arr[:, 3] - pad_y) / scale) / src_h
    if kpts_arr.size:
        kpts_arr = kpts_arr.copy()
        kpts_arr[:, :, 0] = ((kpts_arr[:, :, 0] - pad_x) / scale) / src_w
        kpts_arr[:, :, 1] = ((kpts_arr[:, :, 1] - pad_y) / scale) / src_h
    return boxes_arr, kpts_arr


def make_result(
    seq,
    keypoints,
    confidences,
    boxes_norm,
    kpts_norm,
    infer_ms,
    src_w,
    src_h,
    done_at,
):
    """`/api/state` の `result` になる辞書を作る（numpy の型を残さない）。

    `age_ms` は出す側の時計で決まるため、ここには入れない。代わりに
    `done_at`（結果ができた時刻）を残し、サーバが `age_ms` に直す。
    """
    boxes_arr = np.asarray(boxes_norm, dtype=np.float64).reshape(-1, 4)
    kpts_arr = np.asarray(kpts_norm, dtype=np.float64).reshape(-1, 4, 2)
    conf_arr = np.asarray(confidences, dtype=np.float64).reshape(-1)
    lugs = []
    for i in range(len(conf_arr)):
        lugs.append(
            {
                "box": [float(v) for v in boxes_arr[i]],
                "kpts": [[float(x), float(y)] for x, y in kpts_arr[i]],
                "conf": float(conf_arr[i]),
            }
        )
    return {
        "seq": int(seq),
        "infer_ms": int(round(float(infer_ms))),
        "done_at": float(done_at),
        "src_size": [int(src_w), int(src_h)],
        "lugs": lugs,
    }


def _is_single_name(name) -> bool:
    text = str(name)
    if not text or text in (".", ".."):
        return False
    if "/" in text or "\\" in text or "%" in text or "\x00" in text:
        return False
    # 絶対パス・ドライブ指定（`C:...`）・`..` を含む名前を外す。
    if ".." in text or ":" in text:
        return False
    return True


def resolve_media(folder, name):
    """`/slides/<name>` で出してよいファイルのパス。通らなければ `None`。"""
    if not _is_single_name(name):
        return None
    path_name = Path(str(name))
    if path_name.suffix.lower() not in MEDIA_SUFFIXES:
        return None
    folder_path = Path(folder)
    candidate = folder_path / path_name.name
    # フォルダの内側かの確かめ（シンボリックリンクで外を指す場合も外す）。
    try:
        folder_resolved = folder_path.resolve()
        candidate_resolved = candidate.resolve()
    except OSError:
        return None
    try:
        candidate_resolved.relative_to(folder_resolved)
    except ValueError:
        return None
    if candidate.parent.resolve() != folder_resolved and candidate.name != path_name.name:
        return None
    if not candidate.is_file():
        return None
    return candidate


def load_slides(folder):
    """`folder/slides.yaml` を読んで表示用の形に直す。

    返すのは `{"slides": [...], "warnings": [...], "interval_s": ...}`。
    悪いスライドは飛ばして `warnings` に理由を 1 行足す。
    """
    folder_path = Path(folder)
    yaml_path = folder_path / "slides.yaml"
    if not yaml_path.is_file():
        return {
            "slides": [],
            "warnings": [f"slides.yaml not found: {yaml_path}"],
            "interval_s": 8,
        }
    try:
        data = yaml.safe_load(yaml_path.read_text(encoding="utf-8"))
    except Exception as exc:  # 壊れた YAML は空の一覧で返す
        return {
            "slides": [],
            "warnings": [f"slides.yaml is broken: {exc}"],
            "interval_s": 8,
        }
    if not isinstance(data, dict) or not isinstance(data.get("slides"), list):
        return {
            "slides": [],
            "warnings": ["slides.yaml is broken: 'slides' must be a list"],
            "interval_s": 8,
        }

    interval_s = data.get("interval_s", 8)
    try:
        interval_s = float(interval_s)
    except (TypeError, ValueError):
        interval_s = 8.0

    slides = []
    warnings = []
    for index, entry in enumerate(data["slides"]):
        if not isinstance(entry, dict):
            warnings.append(f"slide {index}: not a mapping, skipped")
            continue
        media = entry.get("media")
        seconds = entry.get("seconds")
        slide = {
            "title": str(entry.get("title", "")),
            "text": str(entry.get("text", "")),
        }
        if media is None or str(media) == "":
            slide["media"] = None
            slide["is_video"] = False
            if seconds is None:
                seconds = interval_s
        else:
            media_text = str(media)
            if not _is_single_name(media_text):
                warnings.append(
                    f"slide {index}: media escapes slides folder: {media_text!r}, skipped"
                )
                continue
            suffix = Path(media_text).suffix.lower()
            if suffix not in MEDIA_SUFFIXES:
                warnings.append(
                    f"slide {index}: unknown media extension: {media_text!r}, skipped"
                )
                continue
            resolved = resolve_media(folder_path, media_text)
            if resolved is None:
                if not (folder_path / Path(media_text).name).is_file():
                    warnings.append(
                        f"slide {index}: media file not found: {media_text!r}, skipped"
                    )
                else:
                    warnings.append(
                        f"slide {index}: media escapes slides folder: {media_text!r}, skipped"
                    )
                continue
            slide["media"] = Path(media_text).name
            slide["is_video"] = suffix in VIDEO_SUFFIXES
            if seconds is None and not slide["is_video"]:
                seconds = interval_s
        slide["seconds"] = None if seconds is None else float(seconds)
        slides.append(slide)

    return {"slides": slides, "warnings": warnings, "interval_s": interval_s}


def browser_command(url, platform, which, user_data_dir=None):
    """全画面で開くブラウザのコマンドの引数。見つからなければ `None`。

    Chromium 系には専用プロフィール `--user-data-dir` を付ける
    （既定プロフィールで開くと `--kiosk` が無視されるため）。
    """
    profile = [f"--user-data-dir={user_data_dir}"] if user_data_dir else []
    if platform in ("win32", "windows"):
        edge = which("msedge")
        if edge is None and _FALLBACK_EDGE.is_file():
            edge = str(_FALLBACK_EDGE)
        if edge is not None:
            return [str(edge), "--kiosk", url, "--edge-kiosk-type=fullscreen", "--no-first-run", *profile]
        chrome = which("chrome")
        if chrome is not None:
            return [str(chrome), "--kiosk", url, "--no-first-run", *profile]
        return None
    if platform in ("linux", "linux2", "linux3"):
        for name in ("chromium-browser", "chromium", "google-chrome"):
            found = which(name)
            if found is not None:
                return [str(found), "--kiosk", "--no-first-run", f"--app={url}", *profile]
        firefox = which("firefox")
        if firefox is not None:
            return [str(firefox), "--kiosk", url]
        return None
    return None
