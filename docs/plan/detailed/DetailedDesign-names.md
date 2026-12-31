# 名前辞書

[DetailedDesign.md](DetailedDesign.md) の詳細。**この文書に無い名前を実装で作ってはいけない。**

> **`DD-1`**: 名前を発明する余地をゼロにする。必要な名前が無いと分かったら、
> **実装する前にこのファイルへ行を足す。**


---

## 0. 命名規則

**案（2026-11-05）。**th-system [DetailedDesign-names.md](../../../../th-system/docs/plan/detailed/DetailedDesign-names.md) §0 に揃え、fk-system [DetailedDesign-names.md](../../../../fk-system/docs/plan/detailed/DetailedDesign-names.md) §0 と同じく名前空間を前に付ける。

| 対象 | 規則 | 例 |
| --- | --- | --- |
| パッケージ | `ss_<領域>` | `ss_msgs` |
| トピック・サービス・アクション | **`/ss/<領域>/<名前>`**（th・fk と同じ ROS 2 のドメインに居るので、`/ss/` を前に付ける） | `/ss/locate/status` |
| 状態 | 大文字スネーク | `RUNNING` |
| 理由 | 小文字スネーク | `camera_too_low` |
| パラメータ | 小文字スネーク。単位を接尾辞に付ける | `status_period_ms` |
| 作業パケット | `WP-<領域>-<番号>` | `WP-LOC-01` |

## 1. 関連システム側の名前（参照のみ・こちらでは発明しない）

結合に関わる相手側の名前の出どころを載せる。**正は相手の文書とコード。名前は写さない。**

| 相手 | 出どころ | 状態 |
| --- | --- | --- |
| hve-system（昇降部） | hve [DetailedDesign-protocol-modules.md](../../../../hve-system/docs/plan/detailed/DetailedDesign-protocol-modules.md) §1〜§4。本システムは名前 `ss`・`operator: auto`・`ceiling_sensor: false`・`busy_label`「画像認識で操作中」で繋ぐ | 2026-11-05 本システムが確かめた。**hve が実機に入れたと知らせるまで、この名前で実装しない・今の昇降部で上昇させない**。2026-11-16 時点: `goto` のファーム（hve `WP-LIFT-14`。`af1eb0f`）まで hve の `main` に入った。**昇降部への書き込みと実機での確認はまだ**。本システムの使い方は [-hve.md](DetailedDesign-hve.md)・§7（案）。**偽の昇降部を相手に実装する**（2026-11-15 ユーザー決定。[-open.md](DetailedDesign-open.md) §1 の 7）。実機で上昇させないのは今のまま |
| hve-system（カメラモジュール） | hve がこれから書く（昇降部の口のあと。hve [ImplementationPlan.md](../../../../hve-system/docs/plan/ImplementationPlan.md) §6 の行 8a） | 未着（2026-11-15 時点で未着手） |

## 2. パッケージ

| パッケージ | 役割 |
| --- | --- |
| `ss_msgs` | 本システムの型（§3）。依頼する側が読み取り専用で取り込む（`ss_ws/src/ss_msgs`） |
| `ss_locator` | 依頼を受けて盤の位置を返すノードと推定（[-core.md](DetailedDesign-core.md)。`ss_ws/src/ss_locator`） |

## 3. 盤の位置を探す口（[-locate.md](DetailedDesign-locate.md)。案）

| 名前 | 種類と型 | 向き | QoS・周期 |
| --- | --- | --- | --- |
| `/ss/locate/panels` | アクション `ss_msgs/action/LocatePanels` | 依頼する側 → 本システム | アクションの既定 |
| `/ss/locate/cleanup_done` | トピック `ss_msgs/msg/CleanupDone` | 本システム → 依頼する側 | reliable・transient_local・depth 10。依頼ごとに 1 回 |
| `/ss/locate/status` | トピック `ss_msgs/msg/LocatorStatus` | 本システム → 依頼する側 | reliable・transient_local・depth 1。`status_period_ms` ごと＋変化時 |

| 型 | 中身 |
| --- | --- |
| `LocatePanels.action` | 依頼: `float32 azimuth_from_rad` / `float32 azimuth_span_rad` / `float32 max_distance_m` / `float32 time_limit_s` / `float32 top_height_m` / `float32 lug_front_inset_m` / `float32 lug_side_inset_m`（この 3 つは版 6） ― 結果: `std_msgs/Header header` / `string reason` / `PanelTop[] panels` / `float32[] seen_from_rad` / `float32[] seen_span_rad` / `float32 cleanup_limit_s`（版 2） ― 途中経過: `string phase` |
| `PanelTop.msg` | `float64 x_m` / `float64 y_m` / `float32 top_height_m` / `bool height_measured` / `float64 yaw_rad` / `float32 width_m` / `float32 depth_m` / `float32 pos_std_m` / `float32 yaw_std_deg` / `int32 lugs` / `bool front_known` / `float64 front_yaw_rad` / `bool depth_measured`（版 3） |
| `CleanupDone.msg` | `std_msgs/Header header` / `unique_identifier_msgs/UUID goal_id` / `string reason` / `bool lift_restored` |
| `LocatorStatus.msg` | `std_msgs/Header header` / `string interface_version` / `string phase` / `unique_identifier_msgs/UUID goal_id` / `string last_reject_reason` |

| 種類 | 名前 |
| --- | --- |
| 終わり方（`reason`） | `completed` / `no_lugs` / `lugs_ungrouped` / `no_image` / `lift_refused` / `camera_too_low` / `ceiling_unknown`（版 2） / `camera_pose_unknown`（版 2） / `canceled` / `timeout` / `human_override` |
| 状態（`phase`） | `IDLE` / `RUNNING` / `CLEANING` |
| 途中経過の段（feedback の `phase`） | `RAISING` / `SCANNING` / `ESTIMATING` |
| 拒否の理由（`last_reject_reason`） | `busy` / `bad_range` / `bad_distance` / `bad_time_limit` |

| パラメータ | 単位 | 既定 | 出どころ |
| --- | --- | --- | --- |
| `max_distance_default_m` | m | 5.0 | [Spec.md](../spec/Spec.md) §1.2「撮り方」（盤まで 5 m 以内） |
| `top_height_default_m` | m | 2.35 | [Spec.md](../spec/Spec.md) §1.1「高さ」 |
| `two_lug_spacing_min_m`・`two_lug_spacing_max_m` | m | 0.5・0.8 | [Spec.md](../spec/Spec.md) §1.2「金具の取り付け角」（2026-11-18 ユーザー決定。金具 2 個から組とみなす間隔。金具の中心どうし） |
| `two_lug_depth_default_m` | m | 0.86 | 奥行きを測れない盤の奥行き（[Spec.md](../spec/Spec.md) §1.1「奥行き」。1 面の 700〜1020 mm の中央） |
| `two_lug_depth_std_m` | m | 0.046 | 測っていない外側の列 1 本ぶんの中心のばらつき（奥行きが 700〜1020 mm に一様なら、中心のずれの標準偏差は `0.32 / (2√12)`） |
| `panel_depth_min_m`・`panel_depth_max_m` | m | 0.70・1.02 | [Spec.md](../spec/Spec.md) §1.1「奥行き」（盤 1 面の奥行き。2026-11-18 ユーザー決定） |
| `lug_front_inset_m`・`lug_side_inset_m` | m | 0.135・0.025 | 金具の中心から天面の縁まで（前面・背面 ／ 側面）。[Spec.md](../spec/Spec.md) §1.1。模擬盤では測った値にする。名前と意味は fk-system の同名の設定と同じ（`WP-EST-08`） |
| `back_to_back_gap_min_m`・`back_to_back_gap_max_m` | m | 0.05・0.35 | **暫定**（背中合わせの継ぎ目の幅＝向かい合う金具の列の間。`2 × lug_front_inset_m` は 0.27 m。上限は 2026-12-29 に 0.30 から上げた。盤の間のすき間と位置の誤差を見込んだ。[-core.md](DetailedDesign-core.md) §4.1） |
| `merge_tol_m` | m | 0.10 | **暫定**（1 面の手前と奥の列をまとめるときの、奥行きの範囲に足す位置の誤差の見込み） |
| `back_to_back_angle_tol_deg` | ° | 10 | **暫定**（かけらをまとめるときの向きの差） |
| `back_to_back_overlap_ratio` | — | 0.5 | **暫定**（かけらをまとめるときの、列に沿った金具の範囲の重なり。短い方に対する割合） |
| `status_period_ms` | ms | 200 | 暫定 |
| `cleanup_timeout_s` | s | 30 | 暫定（**昇降の速さが分からないとき**の後片付けの上限。分かるときは [-locate.md](DetailedDesign-locate.md) §3 の式。過ぎたら手を離して `lift_restored: false`） |
| `cleanup_margin_s` | s | 10 | **暫定**（版 2。後片付けの上限に足す余裕。`WP-LOC-03`） |
| `cleanup_limit_max_s` | s | 200 | **暫定（逆算）**（版 2。`cleanup_limit_s` の取りうる最大。昇降の全行程 1.8 m を 10 mm/s で戻すと 180 s、余裕を足して 190 s。既定の設定（30 mm/s）なら 1.35 m で約 55 s。実機の速さが分かったら見直す。`WP-LOC-03`） |

## 4. ファイル・ディレクトリ

| パス（リポジトリ直下から） | 中身 | git |
| --- | --- | --- |
| `model/` | 学習済みモデル（重み）。どの重みを使うかは SHA-256 で指す（[Spec.md](../spec/Spec.md) §1.2。2026-11-05 ユーザー決定） | **入れない**（`.gitignore` に `model/` を書く） |
| `LICENSE` | AGPL-3.0 の全文 | 入れる |
| `docker/Dockerfile` | 開発・実機で使うイメージ `ss-system:dev`（`ros:humble` が元） | 入れる |
| `scripts/test.sh` | コンテナの中で `colcon build` と `pytest` | 入れる |
| `tools/` | `make_proto_fixture.py`（試作の環境で回す）・`measure_cpu_time.py`・`check_std.py` | 入れる |
| `ss_ws/src/ss_locator/ss_locator/` | `geometry.py`・`assemble.py`・`panels.py`・`scan_plan.py`・`locate_core.py`・`detector.py`・`fakes.py`・`locator_node.py`・（案）`hve_lift_core.py`・`hve_lift.py`（§7）・（待ち）`hve_camera.py`（[-core.md](DetailedDesign-core.md) §1） | 入れる |
| `ss_ws/src/ss_locator/config/locator.yaml` | §3・§5 のパラメータの既定値（ROS 2 のパラメータファイル。ノード名 `locator_node` の下）。純関数の層はこれを読まず、値を引数で受ける | 入れる |
| `ss_ws/src/ss_locator/tests/fixtures/proto_9265d2d.json` | 試作の出力（回帰試験の正解。`WP-EST-01`） | 入れる |
| `docs/plan/source/cpu-time.md`・`std-check.md` | 測った結果（`WP-DET-01`・`WP-EST-02`） | 入れる |

## 5. 推定と流れのパラメータ（[-core.md](DetailedDesign-core.md)）

| パラメータ | 単位 | 既定 | 出どころ |
| --- | --- | --- | --- |
| `model_file` | — | `model/lug_v3_s.pt` | 試作の今のモデル（[source/lifting-lug-pose.md](../source/lifting-lug-pose.md) §1） |
| `model_sha256` | — | `5a4689a9d49d549f61dddb1f2fb375583e2a98ca0333791776e6b140f4e83227` | 試作の `models/lug_v3_s.pt`（`9265d2d` の時点。2026-11-05 実装管理担当が計算） |
| `detect_imgsz` | px | 1280 | 試作の評価（`eval_lug.py`） |
| `detect_conf` | — | 0.25 | 試作の評価（`eval_lug.py`。[source/lifting-lug-pose.md](../source/lifting-lug-pose.md) §4） |
| `scan_camera_height_m` | m | 3.10 | [Spec.md](../spec/Spec.md) §1.2（床から約 2.95〜3.25 m の中央） |
| `min_camera_height_m` | m | 2.95 | [Spec.md](../spec/Spec.md) §1.2（同じ範囲の下端。届かなければ `camera_too_low`） |
| `scan_pitch_down_deg` | ° | 20 | **一番浅い段の中心**（2026-11-25 から。[-core.md](DetailedDesign-core.md) §3）。**暫定（逆算）**: 5 m 先の金具の見下ろしは約 8.5°。縦 27.3° なら上端が約 6.4°。実機で決める（`SS-V2`） |
| `scan_view_down_max_deg` | ° | 70 | **一番深い段の下端**（2026-11-25 ユーザー決定の逆算）: 天板の 0.75 m 上から、機体の中心から水平に約 0.3 m の金具（fk の精度の要求の「手前の金具は 0.3 m ほどまで近い」）は見下ろし約 68°。金具の大きさを見込んで 70°。hve のピッチが届くまで実機の試験では 58° に下げる |
| `scan_overlap_ratio` | — | 0.1 | **暫定**（[Spec.md](../spec/Spec.md) §1.2「少し重なる」） |
| `settle_s` | s | 0.5 | **暫定**（向けてから撮るまで待つ。静止画は最大約 0.1 s 前のコマ: 試作 E13） |
| `image_timeout_s` | s | 5 | **暫定** |
| `camera_mount_x_m`・`camera_mount_y_m` | m | 0 | **実測待ち**（ヨーの回転軸の `base_link` での位置） |
| `camera_forward_offset_m` | m | 0.085 | **実測**（2026-11-30 ユーザー。機構の改めで 0.08 から。ヨーの回転軸からピッチの回転軸まで、水平・前向き。2026-11-18 に「光学中心まで」から改めた） |
| `camera_optical_offset_m` | m | 0.08 | **実測**（2026-11-30 ユーザー。機構の改めで 0.06 から。ピッチの回転軸から光学中心まで、光軸に沿って前。`WP-CAL-02` で足す） |
| `camera_height_offset_m` | m | 1.80 | **実測**（2026-11-30 ユーザー。機構の改めで 1.82 から。昇降量 0 のときピッチの回転軸は床から 1.80 m。昇降部の配信値からピッチの回転軸の床からの高さへ。2026-11-18 に「光学中心」から改めた） |
| `camera_pitch_offset_deg`・`camera_yaw_offset_deg`・`camera_roll_deg` | ° | +12.75・−1.1・+0.6 | **校正の道具で求める**（[-core.md](DetailedDesign-core.md) §2・§2.1。`WP-CAL-02` で足す）。**ピッチは 2026-11-30 に実物の連盤の前で +12.75 に直した**（前面 1.543 m・金具は前面から 135 mm・天板 2.35 m の実測に、指令 3° で手前の金具 1.55〜1.72 m。**ずれはピッチで変わり、指令 20° では +14.9 が要る**。実物の連盤で金具が写ったのは浅い段（指令 3°）なので 12.75）。それまでの値は 2026-11-30 の機構の改め（ガタを無くした）のあとの当てはめ（模擬天板の金具 (1.945, 0.82)・(1.945, 1.34)、7 枚のうちピッチ 11° の 1 枚が 12 cm ずれるので除き、差の平均 1.9 cm）。その前は 2026-11-18 の 3 回目の当てはめで +0.3・−1.0・+3.9（測定用のスマートフォンが触れ、0° を合わせ直したあと。1 回目は −2.6・−5.4・+4.1）。**触れた・0° を合わせ直した・再起動したら当てはめ直す**（hve の答え。[Spec-open.md](../spec/Spec-open.md) §1.2） |
| `camera_K`・`camera_dist` | — | 偽のカメラは合成データの値 | **`WP-CAL-01` で校正** |
| `use_fakes` | — | false | 偽の昇降機・カメラ・検出器を使う（試験・hve とつなぐ前の動作確認だけ。[-packets.md](DetailedDesign-packets.md) `WP-LOC-01`） |
| `fake_fixture` | — | `ss_ws/src/ss_locator/tests/fixtures/proto_9265d2d.json` | 偽のカメラ・検出器の材料（`WP-EST-01`） |
| `fake_scene` | — | 0 | 材料のどのシーンを使うか |

## 6. 金具認識のリアルタイム表示（[-demo.md](DetailedDesign-demo.md)。案）

本番外の道具。本番のノードからは読み込まない。

| 名前 | 種類 | 中身 |
| --- | --- | --- |
| `ss_locator/demo_view.py` | ファイル（純関数） | `fit_to_canvas`・`draw_lugs`・`LatestFrame`（`received`）・`RateMeter`（`tick`・`rate`） |
| `ss_locator/lug_demo.py` | ファイル（つなぐ） | `load_defaults`・`run_demo`・`main` |
| `lug_demo` | 実行ファイル（`setup.py` の `console_scripts`） | `ss_locator.lug_demo:main` |
| `Detector.detect_with_boxes` | メソッド（`detector.py`） | キーポイント (N,4,2)・確信度 (N,)・枠 (N,4) の xyxy を返す。`detect` はこの最初の 2 つを返す |
| `--source`・`--conf`・`--model`・`--headless`・`--max-frames` | `lug_demo` の引数 | [-demo.md](DetailedDesign-demo.md) §3 |
| `tests/test_demo_view.py`・`tests/test_lug_demo.py` | 試験 | `WP-DEMO-01` |
| `scripts/demo.sh` | 起動スクリプト（ホストで動かす） | [-demo.md](DetailedDesign-demo.md) §4.1。引数 `--dry-run` だけはスクリプトのもの |
| `/input` | コンテナの中のパス | `scripts/demo.sh` が動画・フォルダを読み取り専用で mount する場所 |
| `tests/test_demo_script.py` | 試験 | `WP-DEMO-02` |
| `received` | 入力（`LatestFrame` と、それを持つ USB・動画の入力）の属性 | 入力から届いたコマの数（起動からの合計）。フォルダの入力は持たない |
| `fps`・`in_fps`・`src_size` | `show` に渡す結果の鍵 | [-demo.md](DetailedDesign-demo.md) §3 |

パラメータは新しく作らない。既定値は §5 の `model_file`・`model_sha256`・`detect_imgsz`・`detect_conf` を `locator.yaml` から読む。

### 6.1 展示用の版（demo_v2。[-demo2.md](DetailedDesign-demo2.md)。案）

ROS 2 を読み込まない。ホストの Python で `python -m ss_locator.demo2` として動かす。

| 名前 | 種類 | 中身 |
| --- | --- | --- |
| `ss_locator/demo2/` | パッケージ | `__main__.py`（`main`）・`core.py`（純関数）・`server.py`（HTTP とスレッド）・`web/`（`index.html`・`app.js`・`style.css`） |
| `to_source_norm`・`make_result`・`load_slides`・`resolve_media`・`browser_command` | 関数（`core.py`） | [-demo2.md](DetailedDesign-demo2.md) §2 |
| `FrameHub` | クラス（`server.py`） | 最新の JPEG と通し番号を持ち、新しいコマを待つ相手を起こす |
| `/`・`/stream.mjpg`・`/api/state`・`/api/slides`・`/slides/<name>` | HTTP のパス | [-demo2.md](DetailedDesign-demo2.md) §3 |
| `--source`・`--conf`・`--model`・`--slides`・`--port`・`--infer-max-fps`・`--threads`・`--cam-size`・`--cam-fps`・`--jpeg-quality`・`--kiosk` | 引数 | [-demo2.md](DetailedDesign-demo2.md) §6.1 |
| `demo2/slides/`（`slides.yaml`） | リポジトリ直下のフォルダ | スライドの中身（[-demo2.md](DetailedDesign-demo2.md) §4） |
| `demo2/requirements.txt`・`.venv-demo2/` | ファイル・ホストの venv | [-demo2.md](DetailedDesign-demo2.md) §6.3。venv は gitignore |
| `scripts/demo2.sh`・`scripts/demo2.ps1` | 起動スクリプト | 同上。`--setup`（PowerShell は `-Setup`）だけはスクリプトのもの |
| `tests/test_demo2_core.py`・`tests/test_demo2_server.py` | 試験 | `WP-DEMO-04` |

## 7. hve-system の昇降部とつなぐ（[-hve.md](DetailedDesign-hve.md)。案）

相手側の名前（`hello`・`goto`・`release`・`state` のフィールド・止めた理由）は hve の文書が正（§1）。ここには本システムの側の名前だけ載せる。

| 名前 | 種類 | 中身 |
| --- | --- | --- |
| `ss_locator/hve_lift_core.py` | ファイル（純関数） | `LiftLink`・`hello_message` |
| `LiftLink` | クラス | `on_connected`・`on_closed`・`on_state`・`on_command`・`poll`・`lift_state`（[-hve.md](DetailedDesign-hve.md) §2） |
| `hello_message` | 関数 | `hello` の dict を返す（[-hve.md](DetailedDesign-hve.md) §2.1） |
| `ss_locator/hve_lift.py` | ファイル（つなぐ） | `HveLift`（`apply`・`advance`・`close`。[-hve.md](DetailedDesign-hve.md) §5） |
| `LIFT_WS_MODULE_PATH` | 定数（`hve_lift.py`） | `/ws/module`。パラメータにしない |
| `LiftLink.set_speeds` | メソッド | 昇降部の設定から取った上昇・下降の速さを渡す（[-hve.md](DetailedDesign-hve.md) §2.2） |
| `LIFT_SETTINGS_PATH` | 定数（`hve_lift.py`） | `/api/settings` |
| `speeds_from_settings` | 関数（`hve_lift.py`） | 昇降部の設定の本文から、`min`〜`max` に収めた上昇・下降の速さを取り出す。取れなければ `None`（`WP-HVE-01` で足した。2026-11-16 に実装管理担当が登録） |
| `LIFT_MAX_RUN_RETRY` | 定数（`hve_lift_core.py`） | 3。**暫定**（`MAX_RUN` で送り直す回数の上限。[-hve.md](DetailedDesign-hve.md) §4 の 5a） |
| `LIFT_NAME`・`LIFT_BUSY_LABEL` | 定数（`hve_lift_core.py`） | `ss`・「画像認識で操作中」（2026-11-05 に hve と取り決めた値） |
| `LiftState.height_m` の `None` | `locate_core.py` | 高さが読めない（[-hve.md](DetailedDesign-hve.md) §3） |
| `tests/test_hve_lift_core.py`・`tests/test_hve_lift.py`・`tests/lift_stub_server.py` | 試験 | `WP-HVE-01`。`lift_stub_server.py` は試験の中だけで使う小さな WebSocket のサーバ（受けた文を覚え、渡された `state` を送る） |

| パラメータ | 単位 | 既定 | 出どころ |
| --- | --- | --- | --- |
| `hve_lift` | — | false | 昇降機だけ hve の口を使う。`use_fakes` が true のときだけ意味を持つ（カメラが本物になる `WP-HVE-02` までの確認用） |
| `lift_host` | — | `hve-lift.local` | 先方（hve [DetailedDesign-protocol-modules.md](../../../../hve-system/docs/plan/detailed/DetailedDesign-protocol-modules.md) §1.4）。`host` か `host:port`。コンテナの中から名前が引けなければ IP を与える（**実機で確かめる**） |
| `lift_cmd_period_ms` | ms | 100 | 先方（hve が勧める間隔。2026-11-05 に hve へ答えた値） |
| `lift_state_timeout_ms` | ms | 600 | 2026-11-05 に hve へ答えた値（`state` の配信は hve の仮値で 100 ms ごと） |

## 8. 依頼を手で試す道具（[-tester.md](DetailedDesign-tester.md)。案）

テスト用・本番外。`locator_node` からは読み込まない。パラメータは新しく作らない（値は引数で受ける）。

| 名前 | 種類 | 中身 |
| --- | --- | --- |
| `ss_locator/locate_view.py` | ファイル（純関数） | `goal_from_args`・`format_status`・`format_result`・`format_cleanup`・`draw_top_view`・`result_to_dict` |
| `ss_locator/locate_cli.py` | ファイル（つなぐ） | `run_cli`・`main` |
| `locate_cli` | 実行ファイル（`setup.py` の `console_scripts`） | `ss_locator.locate_cli:main` |
| `--from-deg`・`--span-deg`・`--max-distance-m`・`--time-limit-s`・`--yes`・`--status`・`--plot`・`--json`・`--wait-s`・`--cleanup-margin-s` | `locate_cli` の引数 | [-tester.md](DetailedDesign-tester.md) §2 |
| 終了コード 0・2・3・4・5・130 | `locate_cli` | 結果と後片付けの完了を受けた（または依頼を出さずに終わった）・引数の誤り・応えない／版が合わない・依頼できない／拒否・後片付けの完了が届かない・待たずに終わった（[-tester.md](DetailedDesign-tester.md) §3） |
| `tests/test_locate_view.py`・`tests/test_locate_cli.py` | 試験 | `WP-TEST-01` |
| `scripts/ss.sh` | スクリプト（ホストで打つ） | `start`・`status`・`locate`・`logs`・`stop`・`calib`（[-tester.md](DetailedDesign-tester.md) §7。`WP-TEST-02`） |
| `ss-system` | コンテナの名前 | `scripts/ss.sh start` が起こす `locator_node` のコンテナ |
| `out/` | フォルダ（リポジトリ直下。gitignore） | `scripts/ss.sh locate`・`calib` が書く結果 |
| `SS_DOCKER`・`SS_MODEL_PATH`・`SS_START_WAIT_S` | 環境変数（`scripts/ss.sh`） | 呼ぶ docker（既定 `docker`）・モデルの在りか（既定 `model/lug_v3_s.pt`）。この 2 つは試験で差し替えるためだけ ／ 起動を待つ上限（既定 180 s） |
| `tests/test_ss_script.py` | 試験 | `WP-TEST-02`。偽の docker で `scripts/ss.sh` を回す |

## 9. 口の版 2 で足す名前（`WP-LOC-03`。[-locate.md](DetailedDesign-locate.md)）

| 名前 | 種類 | 中身 |
| --- | --- | --- |
| `LiftState.up_speed_m_s`・`LiftState.down_speed_m_s` | `locate_core.py` | 昇降の速さ [m/s]。分からなければ `None`。`HveLift` は昇降部の設定から、`FakeLift` は自分の速さを入れる |
| `LiftState.stopped_reason` の `ceiling_unknown` | `locate_core.py` | 天井の値が無くて上がれない（[-hve.md](DetailedDesign-hve.md) §4 の 4a） |
| `CameraState.pose_known` | `locate_core.py` | カメラの向きが読めるか。偽のカメラは `restart()` で false にする。本物は `WP-HVE-02` |
| `SendResult.cleanup_limit_s` | `locate_core.py` | 結果の `cleanup_limit_s` に入れる値 |
| `INTERFACE_VERSION` | `locator_node.py` | `"2"` |

## 9a. 口の版 3 で足す名前（`WP-LOC-04`。[-locate.md](DetailedDesign-locate.md) §2.3）

| 名前 | 種類 | 中身 |
| --- | --- | --- |
| `PanelTop.depth_measured` | `ss_msgs` の型（最後のフィールド） | 奥行きを測ったか（[-core.md](DetailedDesign-core.md) §4.1） |
| `INTERFACE_VERSION` | `locator_node.py`・`locate_view.py` | `"3"` |

## 9b. 口の版 4 で足す名前（`WP-LOC-05`。[-locate.md](DetailedDesign-locate.md) §2.5）

| 名前 | 種類 | 中身 |
| --- | --- | --- |
| `ss_msgs/msg/LugPoint.msg` | `ss_msgs` の型 | 拾った吊り金具 1 個 |
| `LocatePanels` の結果の `lugs` | `ss_msgs` の型（結果の最後のフィールド） | `LugPoint[]` |
| `SendResult.lugs` | `locate_core.py`（最後のフィールド。既定は空のタプル） | 返す金具の dict（`x_m`・`y_m`・`ring_height_m`・`height_measured`・`pos_std_m`・`confidence`・`views`）の並び |
| `panels.make_lug_points` | 関数 | `fuse` の金具・範囲・天面の高さ → 上の dict の並び（範囲の中だけ・`confidence` の高い順） |
| `INTERFACE_VERSION` | `locator_node.py`・`locate_view.py` | `"4"`（版 5 で `"5"`。§9c） |

## 9c. 口の版 5 で足す名前（`WP-LOC-07`。[-locate.md](DetailedDesign-locate.md) §2.5）

| 名前 | 種類 | 中身 |
| --- | --- | --- |
| `LugPoint.ring_yaw_rad`・`ring_yaw_known`・`ring_yaw_std_deg` | `ss_msgs` の型（`LugPoint` の最後に、この順） | リング面の向き・読めたか・向きの標準偏差 |
| 金具の dict の鍵 | `panels.make_lug_points`・`SendResult.lugs` | 上と同じ名前の 3 つを足す |
| `INTERFACE_VERSION` | `locator_node.py`・`locate_view.py` | `"5"` |
| `panels.RING_YAW_FLOOR_DEG` | 定数（`WP-LOC-08`） | 8.0。`ring_yaw_std_deg` の下限（`hypot` で合わせる） |

## 9d. 口の版 6 で足す名前（`WP-LOC-09`。[-locate.md](DetailedDesign-locate.md) §2.1）

| 名前 | 種類 | 中身 |
| --- | --- | --- |
| `LocatePanels` の依頼の `top_height_m`・`lug_front_inset_m`・`lug_side_inset_m` | `ss_msgs` の型（依頼の最後に、この順）・`GoalRequest`（既定 0.0） | 0 は設定を使う |
| `bad_dimensions` | 拒否の理由 | 3 つのどれかが負・有限でない・上限を超える |
| `LocateCore.top_height_m` | プロパティ | いまの依頼で使う天面の高さ（依頼が無ければ設定）。ノードが金具を床へ戻すときに読む |
| `TOP_HEIGHT_MAX_M`・`LUG_INSET_MAX_M` | 定数（`locate_core.py`） | 2.9・0.5。前者は必要な光学中心の高さ（`min_camera_height_m` 2.95 m）より下 |
| `--top-height-m`・`--lug-front-inset-m`・`--lug-side-inset-m` | `locate_cli` の引数 | 既定 0 |
| `INTERFACE_VERSION` | `locator_node.py`・`locate_view.py` | `"6"` |

## 10. hve-system のカメラモジュールとつなぐ（[-hve.md](DetailedDesign-hve.md) §7。2026-11-17 実装済み）

相手側の名前（`aim`・`state` のフィールド・応答ヘッダ・止めた理由）は hve の文書が正（§1）。

| 名前 | 種類 | 中身 | パケット |
| --- | --- | --- | --- |
| `ss_locator/hve_camera_core.py` | ファイル（純関数） | `CameraLink`・`frame_verdict`・`camera_hello_message` | `WP-HVE-02` |
| `CameraLink` | クラス | `on_connected`・`on_closed`・`on_state`・`on_command`・`poll`・`camera_state` | `WP-HVE-02` |
| `frame_verdict` | 関数 | 静止画の応答の扱い `use`／`retry`／`pose_unknown`／`fail` を返す（[-hve.md](DetailedDesign-hve.md) §7.2） | `WP-HVE-02` |
| `camera_hello_message` | 関数 | カメラモジュールへの `hello`（`ceiling_sensor` を持たない） | `WP-HVE-02` |
| `CameraState.arrived`・`taken_over`・`failed`・`yaw_speed_rad_s` | `locate_core.py` | 向け終えた・人などに取って代わられた・向けられない・ヨーの速さ（`None` 可）。どれも既定は「起きていない」 | `WP-HVE-02` |
| `CameraState.yaw_rad`・`CameraPoint.yaw_rad` の `None` | `locate_core.py` | ヨーの向きが読めない・ヨーは動かさない | `WP-HVE-02` |
| `ss_locator/hve_camera.py` | ファイル（つなぐ） | `HveCamera`（`point`・`release`・`state`・`capture`・`close`） | `WP-HVE-03` |
| `HveLift.modules` | メソッド（`hve_lift.py`） | 昇降部の最後の `state` の `modules`（切れると `None`）。カメラモジュールの居場所を引くのに使う（`WP-HVE-03` で足した。2026-11-17 に実装管理担当が登録） | `WP-HVE-03` |
| `host_from_modules` | 関数（`hve_camera.py`） | `modules` から `hve-cam` の `ip` を取り出す。無ければ `None`（同上） | `WP-HVE-03` |
| `CAMERA_WS_MODULE_PATH`・`CAMERA_SNAPSHOT_PATH` | 定数（`hve_camera.py`） | `/ws/module`・`/api/snapshot` | `WP-HVE-03` |
| `tests/test_hve_camera_core.py`・`tests/test_hve_camera.py`・`tests/camera_stub_server.py` | 試験 | 純関数 ／ 小さなサーバを相手にした試験 ／ 試験の中だけで使う小さなサーバ（WebSocket と静止画） | `WP-HVE-02`／`WP-HVE-03` |

| パラメータ | 単位 | 既定 | 出どころ | パケット |
| --- | --- | --- | --- | --- |
| `aim_timeout_s` | s | 60 | **暫定（逆算）**（向け終えるのを待つ上限。ヨー半周 180° を既定の 10°/s で 18 s。遅い設定でも足りるように） | `WP-HVE-02` |
| `camera_host` | — | 空 | 空なら昇降部の `state.modules` の `hve-cam` の `ip`（hve の勧め） | `WP-HVE-03` |
| `camera_cmd_period_ms` | ms | 100 | 先方（hve が勧める間隔） | `WP-HVE-03` |
| `camera_state_timeout_ms` | ms | 600 | 2026-11-16 に hve へ答えた値 | `WP-HVE-03` |
| `snapshot_min_interval_ms` | ms | 200 | 先方（hve の上限。早すぎると 429） | `WP-HVE-03` |

## 11. カメラの取り付けの校正の道具（[-core.md](DetailedDesign-core.md) §2.1。`WP-CAL-02`。案）

| 名前 | 種類 | 中身 |
| --- | --- | --- |
| `ss_locator/mount_fit.py` | ファイル（純関数） | `fit_mount_offsets`（観測と測った金具の位置 → δθ・δψ・φ と差）・`ground_point`（画素 → 天板の面の点） |
| `ss_locator/mount_calib.py` | ファイル（道具） | 撮る・当てはめる・出す。`setup.py` の `mount_calib` |
| `observations.json` | ファイル（道具が `--out` に書く） | 撮った向き（ヘッダのヨー・ピッチ、rad）・金具の画素・写真の名前と、測った金具の位置・天板の高さ・昇降量。`--from` で読む |
| `tests/test_mount_fit.py`・`tests/test_mount_calib.py` | 試験 | 純関数 ／ 道具（偽のカメラ・偽の検出器） |

| 引数 | 中身 |
| --- | --- |
| `--lugs` | 測った金具の水平の位置（m。`base_link`。`"x,y;x,y"`）。2 個以上 |
| `--top-height-m` | 金具を置いた天板の床からの高さ（m） |
| `--lift-height-m` | 撮るときの昇降量（m。hve の画面で読む） |
| `--poses` | 向ける向き（度。`"ヨー:ピッチ,…"`） |
| `--params-file` | `locator.yaml`（`camera_K`・`camera_dist`・取り付けの値・モデル）。既定は `config/locator.yaml` |
| `--host` | カメラモジュールの IP（既定 `192.168.5.129`） |
| `--out` | 写真と `observations.json` を書くフォルダ |
| `--from` | 撮らずに、このフォルダの `observations.json` から当てはめる（`--lugs` などは json の値を使う） |
| `--fit-height` | 高さも当てはめる（既定はしない） |
| `--reject-m` | これより測った金具から遠い検出を外す（m。既定 0.3。`WP-CAL-03`） |

