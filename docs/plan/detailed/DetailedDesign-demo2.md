# 展示用の金具認識の表示（demo_v2。本番外の道具）

[DetailedDesign.md](DetailedDesign.md) の詳細。**状態: 2026-12-10 案。**入力は [Spec-demo.md](../spec/Spec-demo.md) §5。
名前は [-names.md](DetailedDesign-names.md) §6.1、作業パケットは [-packets.md](DetailedDesign-packets.md) `WP-DEMO-04`。v1 は [-demo.md](DetailedDesign-demo.md)（変えない）。

## 0. 結論

| 項目 | 案 |
| --- | --- |
| 置き場所 | パッケージ `ss_locator` の下に `ss_locator/demo2/`（Python と `web/` の HTML・JS・CSS）。**ROS 2 を読み込まない**（`rclpy`・`ament_index_python` を使わない）。v1 の `demo_view.py`（`fit_to_canvas`・`LatestFrame`・`RateMeter`）と `detector.py`（`Detector`）を使い回す |
| 起動 | ホストで `PYTHONPATH=ss_ws/src/ss_locator python -m ss_locator.demo2 …`。ふつうは起動スクリプト（§6。Linux は `scripts/demo2.sh`、Windows は `scripts/demo2.ps1`） |
| 画面 | Python が手元だけに開く HTTP サーバ（標準ライブラリの `ThreadingHTTPServer`。`127.0.0.1`）。映像は MJPEG で全コマ、認識の結果は JSON。**枠・キーポイントはブラウザが映像の上の `<canvas>` に描く**（映像の JPEG には描かない） |
| 追加の依存 | 無い（HTTP は標準ライブラリ。ブラウザは OS にあるもの） |
| スライド | リポジトリの `demo2/slides/`（`slides.yaml` と画像・動画）。起動時に `--slides <フォルダ>` で替えられる |

## 1. 流れ（スレッド）

| スレッド | すること |
| --- | --- |
| 読む | 入力から 1 コマずつ読み、**コマごとに**: 通し番号を 1 足す → JPEG（品質 `--jpeg-quality`。既定 80）にして映像の箱（`FrameHub`）に置く → 認識用の箱（`LatestFrame`）に置く。入力の速さを `RateMeter` で数える |
| 認識 | `LatestFrame` から最新のコマを取る（無ければ待つ）→ `fit_to_canvas` → `Detector.detect_with_boxes` → 座標を**元のコマの 0〜1 の割合**に戻す（§2 `to_source_norm`）→ 結果の箱に置く。**前の認識の始まりから `1 / --infer-max-fps` 秒たつまでは次を始めない**（既定 0 = 制限なし）。認識の速さを `RateMeter` で数える |
| HTTP | §3。リクエストごとにスレッド（`ThreadingHTTPServer`） |

- **映像の道は認識を待たない。**認識が遅くても、`FrameHub` には入力のコマが全部入る。
- 認識の前に `torch.set_num_threads(--threads)`（既定は `max(1, CPU 数 − 1)`。読む・JPEG・HTTP に 1 つ残す）。
- 入力の開き方:

| `--source` | 開き方 | 終わりまで来たら |
| --- | --- | --- |
| `usb:<N>`（既定 `usb:0`） | Windows は `cv2.VideoCapture(N, cv2.CAP_DSHOW)`、ほかは `cv2.VideoCapture(N)`。開いたあと `--cam-size`（既定 `1280x720`）・`--cam-fps`（既定 30）を頼む（届かなくても続ける） | — |
| 動画のファイル | `cv2.VideoCapture(<パス>)`。**元の fps の速さで**読み進める | **最初に戻ってくり返す**（展示の予備） |

- **USB カメラが読めなくなったら**（抜けた・開けない）、状態を `camera_lost` にし、2 秒ごとに開き直す。開けたら戻る。起動のときに開けなくても終わらない（同じく開き直し続ける）。

## 2. 純関数（`demo2/core.py`）

| 名前 | 中身 |
| --- | --- |
| `to_source_norm(boxes, keypoints, scale, pad, src_w, src_h)` | 1280×720 のキャンバス上の座標を、元のコマの 0〜1 の割合に戻す（`((x − pad_x) / scale) / src_w`。y も同じ）。返すのは `(boxes (N,4), keypoints (N,4,2))` |
| `make_result(seq, keypoints, confidences, boxes_norm, kpts_norm, infer_ms, src_w, src_h, done_at)` | 結果の辞書（§3 `/api/state` の `result`）。金具ごとに `{"box": [x1,y1,x2,y2], "kpts": [[x,y]×4], "conf": 0.00}`。数は JSON にそのまま出せる `float`（numpy の型を残さない） |
| `load_slides(folder)` | `folder/slides.yaml` を読んで §4 の形に直す。**飛ばすもの**: `media` のファイルが無い・拡張子が §4 の表に無い・`media` が `folder` の外を指す（`..`・絶対パス）。飛ばしたら理由を `warnings` に 1 行足す。`slides.yaml` が無い・壊れているときは空の一覧と理由。返すのは `{"slides": [...], "warnings": [...]}` |
| `resolve_media(folder, name)` | `/slides/<name>` で出してよいファイルのパス。`folder` の外・無いファイル・§4 の表に無い拡張子は `None` |
| `browser_command(url, platform, which)` | 全画面で開くコマンドの引数（§6.2）。`platform` と `which`（`shutil.which` の差し替え）を引数で受ける。見つからなければ `None` |

## 3. HTTP（`demo2/server.py`）

**受けるのは `GET`（と `HEAD`）だけ。**ほかは 405。**サーバは何もファイルに書かない**（[Spec-demo.md](../spec/Spec-demo.md) §2「保存しない」）。既定の待ち受けは `127.0.0.1:8765`（`--port`）。

| パス | 返すもの |
| --- | --- |
| `/` | `web/index.html`（`/app.js`・`/style.css` も `web/` から。`web/` の外は出さない） |
| `/stream.mjpg` | `multipart/x-mixed-replace; boundary=frame`。`FrameHub` に新しいコマが来るたびに 1 つ送る（遅い相手には最新だけ送り、間は飛ばす）。相手が切ったら終わる |
| `/api/state` | 下の JSON。`Cache-Control: no-store` |
| `/api/slides` | `load_slides` の結果（**頼まれるたびに読み直す**。止めずに差し替えられる） |
| `/slides/<name>` | `resolve_media` が通したファイル。**`Range: bytes=<a>-<b>` を 1 つだけ扱い、206 で返す**（ブラウザの動画のくり返し再生に要る）。通らなければ 404 |

`/api/state`:

```json
{
  "status": "running | starting | camera_lost | ended",
  "video_fps": 29.8, "infer_fps": 4.1, "infer_ms": 231,
  "conf": 0.25, "src_size": [1280, 720], "frame_seq": 1234,
  "result": {"seq": 1229, "age_ms": 180, "infer_ms": 231,
             "lugs": [{"box": [0.41, 0.22, 0.47, 0.31], "kpts": [[0.44, 0.30], [0.44, 0.25], [0.42, 0.25], [0.46, 0.25]], "conf": 0.91}]}
}
```

- 速さは `RateMeter` のまま（1 秒たつまでは `null`）。`result` は認識がまだ 1 回も無ければ `null`。`age_ms` は結果ができてからの時間（サーバの時計）。
- キーポイントの順は v1 と同じ（根元・リング中心・リング面の両端 2 つ）。

## 4. スライド（`slides.yaml`）

```yaml
interval_s: 8                 # 画像・文だけのスライドの表示時間の既定
slides:
  - media: 01_scene.jpg       # 省略すると文だけ
    title: Blender で現場をつくる
    text: |
      配電盤・吊りボルト・工場や電気室を、
      Python のスクリプトで毎回ちがう形に組み立てます。
    seconds: 10               # 省略: 画像・文は interval_s、動画は 1 回再生し終わるまで
```

| 種類 | 拡張子 |
| --- | --- |
| 画像 | `.jpg` `.jpeg` `.png` `.webp` `.gif` |
| 動画（音なしで再生） | `.mp4` `.webm` |

## 5. 画面（`web/`。1920×1080 横）

外から何も読み込まない（展示の場所でネットにつながらなくても動く）。フォントは OS のもの（`"Yu Gothic UI", "Meiryo", "Noto Sans CJK JP", sans-serif`）。**2〜3 m 離れて読める大きさ**にする。

| 区画 | 置くもの |
| --- | --- |
| 上の帯 | 題（例「AI が配電盤の吊り金具を見つける」）と一行の説明。右に映像が生きている印（「LIVE」） |
| 左（大） | カメラの映像（16:9。縦横比を保って枠に収める）と、その上に重ねた `<canvas>`。金具ごとに枠・キーポイント 4 点（色は凡例と同じ）・確信度（%） |
| 左の下 | 数値のカード: 見つけた金具の数・1 回の認識にかかった時間・認識の速さ（回/秒）・映像の速さ（fps）。案内の一言（「カメラを手に取って、吊りボルトを映してみてください」）と、キーポイントの凡例（根元・リングの中心・リングの両端） |
| 右の列 | スライド: 画像・動画（16:9 の枠）・題・文（数行）・何枚目かの印。切り替えはふわっと入れ替える |

| 振る舞い | 中身 |
| --- | --- |
| 重ね描き | `requestAnimationFrame` ごとに、最新の `result` を描く。`/api/state` は 100 ms ごとに読む。描く位置は、映像が実際に表示されている四角（余白を除いた所）に合わせる |
| 古い結果 | `age_ms` が 600 ms を超えたら薄くし始め、1500 ms で消す |
| カメラが無い | `camera_lost` のときは映像の上に「カメラを接続しています…」。映像が来なくなったら `/stream.mjpg` を 2 秒ごとに開き直す |
| スライドの送り | 最後まで行ったら `/api/slides` を読み直して最初から。スライドが 0 枚なら右の列に題と凡例だけを大きく出す |

## 6. 起動

### 6.1 引数（`python -m ss_locator.demo2`）

| 引数 | 既定 | 中身 |
| --- | --- | --- |
| `--source` | `usb:0` | §1 |
| `--conf` | `locator.yaml` の `detect_conf` | 確信度のしきい値 |
| `--model` | `locator.yaml` の `model_file`（リポジトリ直下からの相対） | 重み。SHA-256 は `locator.yaml` の `model_sha256` で照合（v1 と同じ） |
| `--slides` | `<リポジトリ直下>/demo2/slides` | §4 |
| `--port` | 8765 | 待ち受け（`127.0.0.1` だけ） |
| `--infer-max-fps` | 0（制限なし） | 認識の速さの上限 |
| `--threads` | `max(1, CPU 数 − 1)` | torch のスレッド数 |
| `--cam-size`・`--cam-fps` | `1280x720`・30 | USB カメラに頼む大きさ・速さ |
| `--jpeg-quality` | 80 | 映像の JPEG の品質 |
| `--kiosk` | なし | ブラウザを全画面で開く（§6.2）。無ければ URL を標準出力に出すだけ |

`locator.yaml` は **`ss_ws/src/ss_locator/config/locator.yaml` をファイルの場所から求めて読む**（`ament_index_python` を使わない）。リポジトリ直下も同じくファイルの場所から求める。Ctrl+C で止まり、カメラを放してから終わる。

### 6.2 ブラウザ（`browser_command`）

| OS | 探す順 | 引数 |
| --- | --- | --- |
| Windows | `msedge`（無ければ `C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe`）→ `chrome` | `--kiosk <url> --edge-kiosk-type=fullscreen --no-first-run`（Chrome は `--kiosk <url> --no-first-run`） |
| Linux | `chromium-browser` → `chromium` → `google-chrome` → `firefox` | Chromium・Chrome は `--kiosk --no-first-run --app=<url>`、Firefox は `--kiosk <url>` |

Chromium 系（Edge・Chrome・Chromium）には専用のプロフィール `--user-data-dir=<場所>` を付ける（Windows は `%LOCALAPPDATA%\ss-demo2-browser`、Linux は `~/.cache/ss-demo2-browser`。リポジトリの外）。付けないと、ふだん使いのブラウザが開いているとき `--kiosk` が無視されて普通の窓で開く（2026-12-10 受け入れ検査で決めた）。

### 6.3 起動スクリプト

| スクリプト | 中身 |
| --- | --- |
| `scripts/demo2.sh`（Linux） | リポジトリ直下を求める。`--setup` なら `.venv-demo2` を作って `demo2/requirements.txt` を入れる（torch は CPU 版の索引から）。ふだんは `.venv-demo2` の Python で `PYTHONPATH=<直下>/ss_ws/src/ss_locator python -m ss_locator.demo2 --kiosk <残りの引数>`。venv が無ければ `--setup` を勧めて 1 で終わる。モデルが無ければ置き場所を書いて 1 で終わる |
| `scripts/demo2.ps1`（Windows） | 同じことを PowerShell で（`-Setup`）。venv の Python は `.venv-demo2\Scripts\python.exe`。**UTF-8 の BOM 付きで保存する**（Windows PowerShell 5.1 は BOM なしの日本語を読み違えて構文エラーになる） |
| `demo2/requirements.txt` | `numpy`・`opencv-python`・`pyyaml`・`torch`・`torchvision`・`ultralytics==8.4.194`（Docker と同じ版） |

`.venv-demo2/` は `.gitignore` に足す。`setup.py` の `packages` に `ss_locator.demo2` を、`package_data` に `web/` を入れる（Docker の試験は colcon で install したものを読むため）。

## 7. 試験の考え方

推定の速さは PC で変わるので、**偽の検出器（呼ばれるたびに決まった結果を返す）とメモリの中のコマ**で回す。時間に頼らない（時計を差し替える・偽の検出器が呼ばれるたびに入力へコマを足す）。HTTP は `port=0` で本当に立ててから `urllib` で叩く。
**呼び出し側を縛る**: 「映像は全コマ届く（認識が遅くても）」「認識は最新のコマ」「座標は元のコマの割合」「しきい値が `Detector` まで届く」「何も書かない」「`slides` の外を出さない」は、サーバとつなぐ層を通して確かめる。
