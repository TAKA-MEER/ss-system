# 作業パケット（案）

[DetailedDesign.md](DetailedDesign.md) の詳細。**状態: 2026-11-05 案。**状態の追跡は [ImplementationPlan.md](../ImplementationPlan.md) §4。
各パケットの終わりに「動くもの」が残るように切った。**受け入れ条件はすべてコマンドで確かめる**（[README.md](README.md) §3 の約束 3）。

## 0. 一覧と順番

| パケット | 中身 | 前提 | 着手 |
| --- | --- | --- | --- |
| `WP-ENV-01` | 土台（Docker・型・ライセンス・試験の入口） | — | できる |
| `WP-EST-01` | 推定の移植（幾何・組み立て） | `WP-ENV-01` | できる |
| `WP-DET-01` | 検出と CPU の処理時間（`SS-V3`） | `WP-ENV-01` | できる（`WP-EST-01` と並べてよい） |
| `WP-EST-02` | 返す盤への変換・走査の計画 | `WP-EST-01` | できる |
| `WP-LOC-01` | 依頼の流れ（純関数）と偽の hve | `WP-EST-02`・`WP-DET-01` | できる |
| `WP-LOC-02` | ノード（ROS 2 の配線） | `WP-LOC-01` | できる |
| `WP-EST-03` | 位置の大きな誤差の出どころ（調べるだけ） | `WP-EST-02` | できる |
| `WP-HVE-01` | hve-system の昇降部とつなぐ（2026-11-15 に昇降部の分だけに絞った） | `WP-LOC-02` | 済み（2026-11-16 マージ。実機はまだ） |
| `WP-HVE-02` | カメラモジュールとつなぐ（純関数と `locate_core` の直し） | `WP-LOC-03` | 済み（2026-11-17 マージ） |
| `WP-HVE-03` | カメラモジュールとつなぐ（つなぐ層と、ノードの本物の道） | `WP-HVE-02` | 済み（2026-11-17 マージ。**手での確認は hve の実装待ち**） |
| `WP-CAL-01` | カメラの内部パラメータの校正 | `WP-ENV-01` | 済み（2026-11-18 マージ） |
| `WP-DEMO-01` | 金具認識のリアルタイム表示（本番外の道具） | `WP-DET-01` | できる |
| `WP-DEMO-02` | 金具認識のリアルタイム表示の起動スクリプト | `WP-DEMO-01` | できる |
| `WP-DEMO-03` | 金具認識のリアルタイム表示に速さと入力の解像度を出す | `WP-DEMO-01` | できる |
| `WP-LOC-03` | 口の版 2（理由 2 つ・後片付けの上限・`cleanup_limit_s`） | `WP-HVE-01` | 済み（2026-11-17 マージ） |
| `WP-TEST-01` | 依頼を手で試す道具（テスト用の端末のコマンド） | `WP-LOC-03` | 済み（2026-11-17 マージ） |
| `WP-EST-04` | 四隅が写らない盤と背中合わせの盤を組む（口は変えない） | `WP-EST-02` | 済み（2026-11-18 マージ） |
| `WP-LOC-04` | 口の版 3（`depth_measured`） | `WP-EST-04` | 済み（2026-11-18 マージ） |
| `WP-CAL-02` | カメラの取り付け（光軸に沿った距離・角度のずれ）と校正の道具 | `WP-CAL-01` | 済み（2026-11-18 マージ） |
| `WP-CAL-03` | 校正の道具で外れた検出を捨てる | `WP-CAL-02` | 済み（2026-11-18 マージ） |
| `WP-TEST-02` | ホストから起こすスクリプト（`scripts/ss.sh`）と `test_cli_busy` の揺れの直し | `WP-TEST-01`・`WP-CAL-03` | 済み（2026-11-19 マージ） |
| `WP-TEST-03` | 撮影の記録（1 枚ごとの向き・高さ・検出、求めたときだけ静止画） | `WP-TEST-02` | 済み（2026-11-19 マージ） |
| `WP-SCAN-01` | 走査でピッチも段に振る | `WP-TEST-03` | 済み（2026-11-25 マージ） |
| `WP-TEST-04` | `ss.sh start` に任意のパラメータの上書き（`--param`） | `WP-TEST-02` | 済み（2026-11-25 マージ） |
| `WP-EST-05` | 金具 3〜4 個の組分けを位置だけで決める（輪の向きを使わない） | `WP-EST-04` | 済み（2026-11-26 マージ） |
| `WP-EST-06` | 金具 4 個の大きな盤（幅 1.5 m・奥行き 2.5 m まで）を組む | `WP-EST-05` | 済み（2026-12-02 マージ） |
| `WP-EST-07` | 金具 3 個の大きな盤を組む・大きな長方形の探し方を速くする | `WP-EST-06` | 済み（2026-12-02 マージ） |
| `WP-SCAN-02` | 走査の段を実際の見下ろしで決める・依頼の途中の経過をログに出す | `WP-SCAN-01` | 済み（2026-12-02 マージ） |
| `WP-LOC-05` | 口の版 4（拾った吊り金具の一覧 `lugs`） | `WP-SCAN-02` | 済み（2026-12-02 マージ） |
| `WP-LOC-06` | 依頼の処理中も状態を周期どおり出す（状態は専用のスレッド・検出は子プロセス） | `WP-LOC-05` | できる |
| `WP-LOC-07` | 口の版 5（拾った吊り金具ごとのリング面の向き） | `WP-LOC-05` | 済み（2026-12-13 マージ） |
| `WP-LOC-08` | リング面の向きの標準偏差に下限を持たせる | `WP-LOC-07` | 済み（2026-12-13 マージ） |
| `WP-LOC-09` | 口の版 6（依頼で天面の高さ・縁の寸法を渡す） | `WP-EST-08` | 済み（2026-12-31 マージ） |
| `WP-DEMO-04` | 展示用の金具認識の表示（demo_v2。ホストの Python・ブラウザの全画面・スライド） | `WP-DEMO-03` | できる |

先行試作は `../../lifting-lug-pose` の `9265d2d`。**試作のリポジトリは読むだけで、書き換えない。**

---

## `WP-ENV-01` 土台

**読む節**: [-core.md](DetailedDesign-core.md) §1、[-locate.md](DetailedDesign-locate.md) §2〜§4、[-names.md](DetailedDesign-names.md) §2〜§5。

| やること | 中身 |
| --- | --- |
| Docker | `docker/Dockerfile`。元は `ros:humble`（Ubuntu 22.04）。ultralytics `8.4.194`（試作と同じ版）と、PyTorch の **CPU 版**、pytest を入れる。入らない版があれば入る版にして、パケットの報告に書く |
| 型 | `ss_ws/src/ss_msgs` に [-locate.md](DetailedDesign-locate.md) §2〜§4 の 4 つの型 |
| パッケージ | `ss_ws/src/ss_locator`（ament_python）。中身は空のモジュールと `tests/` |
| ライセンス | リポジトリ直下に `LICENSE`（AGPL-3.0 の全文）（[Spec.md](../spec/Spec.md) §1.2） |
| git から外す | `.gitignore` に `model/`（[-names.md](DetailedDesign-names.md) §4） |
| 入口 | `scripts/test.sh`: コンテナの中で `colcon build` と `pytest` を回す |

**受け入れ条件**:

```bash
docker build -t ss-system:dev -f docker/Dockerfile .
docker run --rm -v "$PWD":/ws ss-system:dev bash scripts/test.sh          # 0 で終わる
docker run --rm -v "$PWD":/ws ss-system:dev bash -c \
  "cd /ws/ss_ws && colcon build && . install/setup.bash && ros2 interface show ss_msgs/action/LocatePanels"
                                                                          # -locate.md §2.1・§2.2 のフィールドが並ぶ
docker run --rm ss-system:dev python3 -c "import torch; assert not torch.cuda.is_available()"
git check-ignore model/x.pt                                               # model/x.pt と出る
```

## `WP-EST-01` 推定の移植

**読む節**: [-core.md](DetailedDesign-core.md) §0〜§2。

| やること | 中身 |
| --- | --- |
| 写す | 試作の `src/common.py` の `undistort_rays`（と、それが使うもの）→ `geometry.py`。`src/assemble_lugs.py` の `lift`・`fuse`・`group`・`fit` と、それが使う関数・定数 → `assemble.py`。**先頭に元のファイル名と `9265d2d` を書く** |
| 直す | 天板の高さを定数 `PANEL_H` から引数 `top_height_m` にする。`orient_rows` は写さない |
| 足す | `geometry.camera_T`（[-core.md](DetailedDesign-core.md) §2） |
| 試験の材料 | 試作の環境（Windows の `.venv`）で、`robot_v3_test` の 10 シーンについて、カメラの `K`・`dist`・`T`・検出（試作の `results/lug_v3_on_v3_test/preds.json`）と、**試作の `assemble` から `orient_rows` を抜いた出力**を JSON に書き出し、`ss_locator/tests/fixtures/proto_9265d2d.json` に置く。書き出す道具は `tools/make_proto_fixture.py`（試作の環境で回す。このリポジトリに置く） |

**受け入れ条件**（`scripts/test.sh` の中で回る）:

| 試験 | 確かめること |
| --- | --- |
| `test_assemble_matches_proto` | 材料の 10 シーンで、盤の数・中心（1 mm 以内）・正面の向き（0.01° 以内）・幅・奥行（1 mm 以内）・金具の数が試作と同じ |
| `test_camera_T_roundtrip` | `camera_T` で作った `T` で `base_link` の点を射影し、`undistort_rays` で戻すと、その点の水平面との交点が元の点に 1 mm 以内で戻る（ヨー −π〜π・見下ろし 0〜40° の格子） |
| `test_camera_T_axes` | ヨー 0・見下ろし 0 で、カメラの z が `base_link` の +x、x が −y、y が −z。ヨー +90° で z が +y |
| `test_top_height_param` | `top_height_m` を変えると、根元の z の平面が変わる（2.35 と 2.0 で結果が違い、2.0 では z = 2.0 の平面に乗る） |

## `WP-DET-01` 検出と CPU の処理時間

**読む節**: [-core.md](DetailedDesign-core.md) §0・§1、[-names.md](DetailedDesign-names.md) §4・§5。

| やること | 中身 |
| --- | --- |
| 検出 | `detector.py`。`model/` の重みを `model_sha256` と照合してから読む。違えば読まずに止まる。`imgsz` 1280・確信度 `detect_conf` で 1 枚を検出し、キーポイント (N,4,2) と確信度 (N,) を返す |
| 時間 | `tools/measure_cpu_time.py`。コンテナの中の CPU で、`robot_v3_test` の画像 50 枚の 1 枚あたりの時間（最初の 1 枚を除いた中央値・90%）を測り、`docs/plan/source/cpu-time.md` に機種・CPU・版・結果を書く |

**受け入れ条件**:

```bash
sha256sum model/lug_v3_s.pt                  # model_sha256 と同じ
docker run --rm -v "$PWD":/ws -v <試作>/data:/proto_data:ro ss-system:dev \
  python3 /ws/tools/measure_cpu_time.py --images /proto_data/synthetic/robot_v3_test --n 50
```

| 試験 | 確かめること |
| --- | --- |
| `test_detector_matches_proto` | 試作の `preds.json` の 5 枚で、確信度 0.25 以上の検出の数が同じで、キーポイントが 1 px 以内（CPU と GPU の差の分） |
| `test_detector_rejects_bad_hash` | 重みの SHA-256 が違うと例外を出し、モデルを読まない |

**結果は [Spec-open.md](../spec/Spec-open.md) `SS-V3` に記録し、目標の時間を fk-system と決める材料にする。**遅すぎれば、CPU 向けの形式への変換を別パケットに切る。

## `WP-EST-02` 返す盤への変換・走査の計画

**読む節**: [-core.md](DetailedDesign-core.md) §3・§4、[-locate.md](DetailedDesign-locate.md) §1・§2.3。

| やること | 中身 |
| --- | --- |
| `panels.py` | [-core.md](DetailedDesign-core.md) §4 の表のとおり。範囲と距離での絞り込みも |
| `scan_plan.py` | [-core.md](DetailedDesign-core.md) §3 のとおり。角度の正規化（−π〜π） |
| 確からしさの当てはまり | `tools/check_std.py`: 材料（`WP-EST-01`）と `robot_v3_test` の真値で、位置の誤差 ÷ `pos_std_m`、向きの誤差 ÷ `yaw_std_deg` の分布を出し、`docs/plan/source/std-check.md` に書く。**合わなければ式を変えず報告する**（式を変えるのは設計書の側） |

| 試験 | 確かめること |
| --- | --- |
| `test_base_edge_faces_robot` | 機体の前 3 m・左 3 m・後ろ 3 m に、向きを 0°・30°・90° に変えた矩形を置くと、`yaw_rad` が中心から原点へ向かう向きと 45° 以内で、`width_m` がその辺の長さ |
| `test_width_depth_swap` | 同じ矩形を 90° 回すと、`width_m` と `depth_m` が入れ替わらない（機体側の辺の長さが幅のまま） |
| `test_filter_range_distance` | 範囲の外・`max_distance_m` より遠い盤を返さない。0 をまたぐ範囲・全周でも |
| `test_scan_yaws` | 幅が `hfov` 以下で 1 枚。幅 90°・`hfov` 60°・重なり 10% で、両端が範囲に合い、隣どうしの間隔が `step` 以下。全周で等間隔 |
| `test_seen_ranges` | 撮れた画像だけから見た方向の範囲を作り、重なりをまとめ、依頼の範囲で切る |
| `test_no_lugs_vs_ungrouped` | 金具が 0 個なら `no_lugs`、1 個以上で盤が 0 面なら `lugs_ungrouped` |
| `test_diagonal_pair` | 対角の金具 2 個の盤を返し、`yaw_std_deg` が 90・`front_known` が false・中心が 2 個の中点 |

## `WP-LOC-01` 依頼の流れ（純関数）と偽の hve

**読む節**: [-core.md](DetailedDesign-core.md) §5・§6、[-locate.md](DetailedDesign-locate.md) §2・§3、[-names.md](DetailedDesign-names.md) §3・§5。

| やること | 中身 |
| --- | --- |
| `locate_core.py` | [-core.md](DetailedDesign-core.md) §5 の状態遷移。ROS 2・ultralytics を読み込まない。**時刻と出来事を受けて、命令の並びを返すだけ**（下の表）。画像の検出と金具を床に戻す処理は呼ばない（つなぐ層が行い、結果の金具を出来事として渡す） |
| `fakes.py` | 偽の昇降機・偽のカメラ・偽の検出器（下の表）。純 Python |

**`locate_core` の出来事と命令**（名前は Python の型名。ここに無いものは作らない）:

| 向き | 名前 | 中身 |
| --- | --- | --- |
| 出来事 | `GoalRequest` | 依頼 4 つの値。受け付けの判定（[-locate.md](DetailedDesign-locate.md) §2.1）は `accept(goal, now)` が返す（受けた／拒否の理由） |
| 出来事 | `Cancel` | 取り消し |
| 出来事 | `LiftState` | 昇降部の高さ（配信値）・目標に着いたか・止まった理由の種類（`none`／`ceiling`（天井などで上がれない）／`refused`／`human`） |
| 出来事 | `CameraState` | 今のヨー・ピッチの目標角、再起動した印 |
| 出来事 | `FrameDone` | 撮って検出し床に戻した結果: そのときのヨーと金具の観測（`assemble.lift` の出力）。失敗なら `ok: false` |
| 出来事 | `Tick` | 時刻だけ |
| 命令 | `LiftGoto(height_m)`・`LiftRelease` | 昇降部へ |
| 命令 | `CameraPoint(yaw_rad, pitch_down_rad)`・`CameraRelease`・`RequestFrame` | カメラモジュールへ（`RequestFrame` は向けて `settle_s` 待ったあと） |
| 命令 | `SendFeedback(phase)`・`SendResult(reason, panels, seen_from, seen_span)`・`SendCleanupDone(reason, lift_restored)` | 依頼する側へ。`panels` は `panels.to_panel_top` の dict |

**偽の hve と検出器**（`fakes.py`）:

| 名前 | 中身 |
| --- | --- |
| `FakeLift` | 目標の高さへ一定の速さ（既定 0.2 m/s）で動き、着いたら `arrived`。上限の高さ（既定 なし）を超える目標では上限で止まり `ceiling`。`refuse=True` なら `refused`。`take_over()` で `human` |
| `FakeCamera` | 材料 `proto_9265d2d.json` の 1 シーンを持つ。`point(yaw, pitch)` を受け、`capture()` で**そのシーンの視点のうち、カメラの向き（`T` の z 軸の方位）がヨーに最も近いもの**を返す（`K`・`dist`・`T`・視点の番号）。`fail=True` なら返さない。`restart()` で再起動の印を立て、ピッチの目標角を 0 にする |
| `FakeDetector` | 視点の番号を受け、材料のその視点の検出（`kp`・`conf`）を返す |

偽の外部パラメータは材料の `T` をそのまま使う（`base_link` = 試作のワールド）。**本物のカメラでは `geometry.camera_T` で作る。偽のときだけ材料の `T` を使う分岐は、つなぐ層（`WP-LOC-02`）の 1 か所に置く。**

| 試験 | 確かめること |
| --- | --- |
| `test_core_reject_*` | 拒否の 4 種（`bad_range`・`bad_distance`・`bad_time_limit`・`busy`（実行中と後片付け中の両方）） |
| `test_core_reason_*` | 9 種の `reason` それぞれへ至る道筋（偽の昇降機・カメラ・検出器と組んで回す） |
| `test_core_partial` | 時間切れ・取り消し・人の割り込みでも、それまでに撮った分の盤と見た範囲を返す |
| `test_core_cleanup_restores` | 後片付けで昇降機の高さ・ヨー・ピッチを受け付け時の値へ戻す命令を出し、`SendCleanupDone` は `SendResult` のあとに 1 回だけ |
| `test_core_human_no_restore` | `human_override` では `LiftGoto`・`CameraPoint` を出さずに手を離す |
| `test_core_cleanup_timeout` | 後片付けが `cleanup_timeout_s` を過ぎたら手を離し `lift_restored: false` |
| `test_core_restart_discards` | 再起動の印のあいだに来た `FrameDone` を捨て、そのヨーを撮り直す |
| `test_core_end_to_end_fixture` | 材料の 1 シーンで全周を依頼し、`completed` と 1 面以上の盤が返る |

**変異チェック（実装管理担当が自分で回す）**: `locate_core.py` の中で (1) `SendCleanupDone` を `SendResult` より先に出す、(2) `human_override` で昇降機を戻す、(3) 後片付けでヨーを戻す命令を外す、(4) 後片付け中に依頼を受け付ける、のそれぞれで試験が落ちること。

## `WP-LOC-02` ノード（ROS 2 の配線）

**読む節**: [-locate.md](DetailedDesign-locate.md) 全部、[-core.md](DetailedDesign-core.md) §1・§5、[-names.md](DetailedDesign-names.md) §3・§5。

| やること | 中身 |
| --- | --- |
| `locator_node.py` | アクション `/ss/locate/panels`・`/ss/locate/cleanup_done`・`/ss/locate/status` と `locate_core` の配線。`locate_core` の命令を実行し、出来事を渡す。`use_fakes` のときは `fakes.py` を使う（本物の hve は `WP-HVE-01`）。撮った画像の検出 → `assemble.lift` はここで行う |
| `config/locator.yaml`・`setup.py` | [-names.md](DetailedDesign-names.md) §3・§5 のパラメータを全部入れ、`ros2 run ss_locator locator_node` で起動できるようにする |

| 試験 | 確かめること |
| --- | --- |
| `test_node_cleanup_after_result` | ノードを起動し、依頼して、**結果より先に `cleanup_done` が来ない**・**受け付けた依頼に 1 回だけ来る** |
| `test_node_busy_reject` | 実行中・後片付け中の依頼は拒否され、`last_reject_reason` が `busy` |
| `test_node_status_period` | `status` が `status_period_ms` ごとに来る |

**受け入れ条件**（自分の手でも）:

```bash
docker run --rm -v "$PWD":/ws ss-system:dev bash scripts/test.sh
# 2 つ目の端末で同じコンテナに入り:
ros2 run ss_locator locator_node --ros-args -p use_fakes:=true
ros2 action send_goal /ss/locate/panels ss_msgs/action/LocatePanels   "{azimuth_from_rad: -3.14, azimuth_span_rad: 6.28, max_distance_m: 0.0, time_limit_s: 120.0}" --feedback
ros2 topic echo /ss/locate/cleanup_done
```

**変異チェック（実装管理担当が自分で回す）**: `locator_node.py` の中で (1) `cleanup_done` を出す呼び出しを結果を返す前に移す、(2) 実行中でも依頼を受け付ける、のそれぞれで試験が落ちること。

## `WP-EST-03` 位置の大きな誤差の出どころ（調べるだけ）

**読む節**: [source/std-check.md](../source/std-check.md)、[-core.md](DetailedDesign-core.md) §4。

`tools/check_std.py` の結果のうち、位置の誤差 ÷ `pos_std_m` が 2 を超える盤を、金具の数（2／3／4）・対角か・正面が分かるか・カメラからの距離・誤差の向き（基準の辺に沿う／直交）で分けて数え、`docs/plan/source/std-check.md` に足す。**式は変えない。**結果を見て、確からしさの式を直すかを決める（[-open.md](DetailedDesign-open.md) §1 の 5）。

## `WP-HVE-01` hve-system の昇降部とつなぐ

**状態: 2026-11-15 案。同日ユーザーが着手を決めた**（hve と話し合って接続部を作る）。**このパケットでは実機の昇降部に繋がない。**

**読む節**: [-hve.md](DetailedDesign-hve.md) §0〜§5、[-core.md](DetailedDesign-core.md) §5、[-names.md](DetailedDesign-names.md) §5・§7。相手の形は hve [DetailedDesign-protocol-modules.md](../../../../hve-system/docs/plan/detailed/DetailedDesign-protocol-modules.md) §1〜§3 と hve [DetailedDesign-protocol.md](../../../../hve-system/docs/plan/detailed/DetailedDesign-protocol.md) §2.2（`state` の今の欄）。**hve のリポジトリは読むだけで、書き換えない。**

| やること | 中身 |
| --- | --- |
| `hve_lift_core.py` | `LiftLink`・`hello_message`（[-hve.md](DetailedDesign-hve.md) §2〜§4）。WebSocket・ROS 2 を読み込まない |
| `hve_lift.py` | `HveLift`（[-hve.md](DetailedDesign-hve.md) §5） |
| `locate_core.py` | `LiftState.height_m` の `None` を受ける（[-hve.md](DetailedDesign-hve.md) §3）。`stopped_reason` の `ceiling_unknown` を `ceiling` と同じに扱う（理由を分けて返すのは `WP-LOC-03`）。ほかは変えない |
| `locator_node.py`・`config/locator.yaml` | [-names.md](DetailedDesign-names.md) §7 のパラメータ 4 つと、`hve_lift` が true のときの差し替え |
| Docker | `docker/Dockerfile` に `websockets` を足す。足した版をパケットの報告に書く |

**受け入れ条件**: `docker run --rm -v "$PWD":/ws ss-system:dev bash scripts/test.sh` が 0 で終わる（今までの試験も通る）。**実時間で待つ試験は、小さなサーバを相手にする `test_hve_lift.py` だけにし、純関数の試験は時刻を引数で渡す。**

| 試験 | 確かめること |
| --- | --- |
| `test_hello_fields` | `hello` が [-hve.md](DetailedDesign-hve.md) §2.1 の値で、`busy_label` が UTF-8 で 48 バイト以下。`ceiling_sensor` は false |
| `test_goto_repeats_same_press` | `LiftGoto` のあと、`poll` が `lift_cmd_period_ms` ごとに同じ `press`・`target_mm`・`speed` の `goto` を返し、`ceiling` を持たない。周期の途中では返さない |
| `test_new_goto_increments_press` | 2 つ目の `LiftGoto` で `press` が増える。繋ぎ直しても戻らない |
| `test_arrived_needs_same_goto` | `state.goto` が `ARRIVED` でも、`by`・`press`・`target_mm` のどれかが違えば `arrived` は false。**前の `press` で着いたままの `state` を、次の `LiftGoto` の直後に渡しても false** |
| `test_stops_sending_after_arrived` | 着いたあと `poll` は `goto` を返さない |
| `test_human_takeover_stops_sending` | [-hve.md](DetailedDesign-hve.md) §4 の 1・2・3 のそれぞれで `stopped_reason` が `human` になり、**その次の `poll` から `goto` を返さない**。3 は着いたあと（送っていない間）でも |
| `test_idle_ignores_owner` | 命令が無い間は、持ち主が人でも `stopped_reason` は `none` |
| `test_reason_table` | [-hve.md](DetailedDesign-hve.md) §4 の 4・4a・5・6 の名前を 1 つずつ（`CEILING_STALE` は `ceiling_unknown`）。知らない名前は `refused`。上昇の `BOTTOM` は `refused` |
| `test_speed_from_settings` | `set_speeds(30, 20)` のあと、上昇の `goto` の `speed` が 30、下降が 20。**`set_speeds` の前の `LiftGoto` は `goto` を返さず `refused`** |
| `test_max_run_retries` | `MAX_RUN` で `press` が増えた `goto` を返し続け、`LIFT_MAX_RUN_RETRY` 回を超えると `refused` |
| `test_target_range_down_refused` | 下降の `TARGET_RANGE` は `refused`（上昇は `ceiling`） |
| `test_hve_lift_reads_settings` | 小さなサーバの `/api/settings` の `lift_up`・`lift_down` の `init` を読み、`min`〜`max` に収めた値が `goto` の `speed` に入る。設定が取れないと `goto` が届かない |
| `test_height_unknown` | `height_ok` が false・`state` をまだ受けていない・`lift_state_timeout_ms` より古い、のそれぞれで `height_m` が `None` |
| `test_stale_requests_reconnect` | 最後の `state` から `lift_state_timeout_ms` を過ぎると `poll` が「繋ぎ直す」を返し、命令の途中なら `refused`。繋ぎ直して新しい `state` が来ても、その命令の `goto` は返さない |
| `test_release_once` | `LiftRelease` で `release` が 1 回だけ出て、`press` は最後の `goto` と同じ。命令が無ければ出ない |
| `test_core_height_none_refused` | `locate_core`: 受け付けのとき `height_m` が `None` なら、`LiftGoto` を出さずに `lift_refused`・`lift_restored: false` |
| `test_hve_lift_hello_first` | 小さなサーバに繋ぐと、最初に届く文が `hello`。切って繋ぎ直させても、また `hello` から |
| `test_hve_lift_goto_and_release` | `apply(LiftGoto)` で `goto` が続けて届き、サーバが `ARRIVED` を送ると `advance` が `arrived` を返して `goto` が止まる。`apply(LiftRelease)` で `release` が届く |
| `test_hve_lift_reconnects_when_silent` | サーバが `state` を送るのをやめると、`HveLift` が自分で閉じて繋ぎ直す |
| `test_node_uses_hve_lift` | `use_fakes`・`hve_lift` を true にしてノードを起こし、小さなサーバを昇降部に見立てて依頼すると、`goto` が届き、サーバが人の持ち主を送ると結果が `human_override` で、**そのあと `goto` が届かない** |

**変異チェック（実装管理担当が自分で回す）**: (1) `hve_lift_core.py` で `press` を照らさずに `ARRIVED` を着いたとみなす、(2) 人の割り込みのあとも `goto` を返し続ける、(3) [-hve.md](DetailedDesign-hve.md) §4 の 3 を `refused` にする、(4) `hve_lift.py` で `poll` が返した文を送らない、(5) `locator_node.py` で `hve_lift` が true でも `FakeLift` を使う、のそれぞれで試験が落ちること。

**実装管理担当が手で確かめる**（hve の偽の昇降部を相手に。hve の道具の動かし方は hve の `docs/使い方.md` に従う）:

```bash
# hve のリポジトリで偽の昇降部を起こす（ポートは例）
python tools/fake_lift_server.py --port 18080
# ss のコンテナ（--network host）の中で
ros2 run ss_locator locator_node --ros-args -p use_fakes:=true -p hve_lift:=true \
  -p lift_host:=127.0.0.1:18080 -p camera_height_offset_m:=1.9
ros2 action send_goal /ss/locate/panels ss_msgs/action/LocatePanels \
  "{azimuth_from_rad: -3.14, azimuth_span_rad: 6.28, max_distance_m: 0.0, time_limit_s: 120.0}" --feedback
```

| 場面 | 見ること |
| --- | --- |
| 天井の値の出どころが繋がっていない | 昇降機が上がらず、結果が `camera_too_low`（ログに `CEILING_STALE`） |
| hve の `python tools/lift_probe.py ws://127.0.0.1:18080/ws/module --name hve-cam` を動かし、`c` キーで天井を遠い値にした（2026-11-16 hve の答え。キーを押さなければ持ち主にならない） | 上がって `completed`、終わると元の高さへ戻り、`cleanup_done` の `lift_restored` が true |
| 上がっている途中に、偽の昇降部の画面から人が操作した | すぐ `goto` が止まり、結果が `human_override`、昇降機は戻らない |

`camera_height_offset_m` の 1.9 は、この確認のためだけの値（hve「下端のとき機体は約 1900 mm」から。光学中心の実測値ではない）。

## `WP-HVE-02` カメラモジュールとつなぐ（純関数と `locate_core` の直し）

**状態: 2026-11-16 案。**`WP-LOC-03` のあとに着手する（同じ `locate_core.py` を触るため）。

**読む節**: [-hve.md](DetailedDesign-hve.md) §7.0〜§7.3、[-core.md](DetailedDesign-core.md) §5、[-names.md](DetailedDesign-names.md) §10。相手の形は hve [DetailedDesign-protocol-ss.md](../../../../hve-system/docs/plan/detailed/DetailedDesign-protocol-ss.md)（読むだけ）。

| やること | 中身 |
| --- | --- |
| `hve_camera_core.py` | `CameraLink`・`frame_verdict`・`camera_hello_message`（[-hve.md](DetailedDesign-hve.md) §7.1・§7.2）。WebSocket・HTTP・ROS 2 を読み込まない |
| `locate_core.py` | [-hve.md](DetailedDesign-hve.md) §7.3 の表 |
| `fakes.py` | `FakeCamera` が `arrived` を返す。`take_over()`・`fail_aim` を足す（試験用） |
| `locator_node.py`・`config/locator.yaml` | `aim_timeout_s` |

| 試験 | 確かめること |
| --- | --- |
| `test_camera_hello_fields` | `name` が `ss`・`operator` が `auto`・`ceiling_sensor` の欄が無い |
| `test_aim_converts_angles` | `CameraPoint(radians(90), radians(20))` で `aim` の `yaw_deg` が 90・**`pitch_deg` が −20**。ヨー 190° は −170° に直る |
| `test_aim_without_yaw` | `yaw_rad` が `None` なら `aim` に `yaw_deg` が無く、`pitch_deg` はある |
| `test_camera_state_converts_back` | `state` の `pitch_deg` −20・`yaw_deg` 88.5 が、見下ろし 20°・ヨー 88.5° になる。`yaw_deg` が `null` なら `yaw_rad` は `None` |
| `test_camera_arrived_needs_same_aim` | `press` が違う `ARRIVED` は着いたとみなさない |
| `test_camera_taken_over` | [-hve.md](DetailedDesign-hve.md) §7.1 の 1 の 3 つそれぞれで `taken_over` になり、次の `poll` から `aim` を返さない。着いたあとでも |
| `test_camera_pose_unknown` | 2 の 3 つそれぞれで `pose_known` が false |
| `test_camera_failed` | 3 の名前を 1 つずつと、知らない名前・`state` が古い |
| `test_frame_verdict_table` | [-hve.md](DetailedDesign-hve.md) §7.2 の表の行を 1 つずつ。**`X-Still-Ms` が `X-Frame-Age-Ms` より小さいと `retry`、等しい・大きいと `use`** |
| `test_core_settle_after_arrived` | `CameraPoint` のあと、`arrived` が来るまで `RequestFrame` を出さない。`arrived` から `settle_s` たって初めて出す |
| `test_core_aim_timeout` | `aim_timeout_s` たっても着かなければ `no_image` |
| `test_core_camera_taken_over` | 走査の途中でカメラを取って代わられると `human_override`。昇降機もカメラも戻さない |
| `test_core_camera_failed` | `failed` で `no_image`。後片付けはする |
| `test_core_cleanup_waits_camera` | 昇降機が先に着いても、カメラが着くまで `SendCleanupDone` を出さない |
| `test_core_cleanup_limit_includes_yaw` | 昇降機の分 20 s・ヨーを戻す分 36 s（180° を 5°/s）・余裕 10 s で `cleanup_limit_s` が 46 |

**変異チェック（実装管理担当が自分で回す）**: (1) ピッチの符号を逆にしない、(2) `arrived` を待たずに `settle_s` を数える、(3) カメラを取って代わられても続ける、(4) 後片付けでカメラを待たない、(5) `X-Still-Ms` の比べ方を逆にする、のそれぞれで試験が落ちること。

## `WP-HVE-03` カメラモジュールとつなぐ（つなぐ層と、ノードの本物の道）

**状態: 2026-11-16 案。**

**読む節**: [-hve.md](DetailedDesign-hve.md) §5・§7.4、[-core.md](DetailedDesign-core.md) §2、[-names.md](DetailedDesign-names.md) §5・§10。

| やること | 中身 |
| --- | --- |
| `hve_camera.py` | `HveCamera`（[-hve.md](DetailedDesign-hve.md) §7.4） |
| `locator_node.py`・`config/locator.yaml` | `use_fakes` が false のときの本物の道（`HveLift`・`HveCamera`・`Detector`・`geometry.camera_T`）。パラメータ 4 つ |
| `tests/camera_stub_server.py` | 試験の中だけで使う小さなサーバ。`/ws/module` で受けた文を覚えて `state` を送り、`/api/snapshot` で渡された JPEG とヘッダを返す |

| 試験 | 確かめること |
| --- | --- |
| `test_hve_camera_hello_first` | 繋ぐと最初に `hello`。繋ぎ直してもまた `hello` から |
| `test_hve_camera_aim_and_release` | `point` で `aim` が続けて届き、`ARRIVED` で止まる。`release` が届く |
| `test_hve_camera_capture_uses_headers` | 返った向きが、`state` ではなく応答ヘッダの値（ピッチは符号を逆に） |
| `test_hve_camera_capture_retries` | 1 回目が 503、2 回目が動いている間のコマ、3 回目が使えるコマのとき、3 回目を返す。取り直しの間隔が `snapshot_min_interval_ms` 以上 |
| `test_hve_camera_capture_times_out` | 503 が続くと `image_timeout_s` で失敗を返す |
| `test_hve_camera_host_from_lift` | `camera_host` が空のとき、昇降部の `state.modules` の `hve-cam` の `ip` に繋ぐ |
| `test_node_real_path_uses_camera_T` | `use_fakes` を false にし、小さなサーバ 2 つ（昇降部・カメラ）と偽の検出器で依頼すると、金具を床に戻すのに使った外部パラメータが、応答のヨー・ピッチと昇降部の高さから `geometry.camera_T` で作ったものと同じ |
| `test_node_real_path_no_camera` | カメラモジュールに繋がらないと、動かさずに `camera_pose_unknown` |

**受け入れ条件**: `scripts/test.sh` が 0 で終わる。**実装管理担当が手で確かめるのは、hve の偽のカメラモジュールが新しい口に対応してから**（hve の知らせ待ち）。モデルを使う本物の検出は、`model/` を置いた本体で実装管理担当が回す。

**変異チェック（実装管理担当が自分で回す）**: (1) 外部パラメータに `state` の向きを使う、(2) 取り直しの間隔を空けない、(3) `use_fakes` が false でも偽のカメラを使う、のそれぞれで試験が落ちること。

## `WP-CAL-01` カメラの内部パラメータの校正（済み）

2026-11-18 に実装管理担当がユーザーと実機で行った（作業エージェントには出していない）。hve のカメラモジュールの `/api/snapshot`（1280×720）でチェッカーボード（9×6 交点・1 マス 23.7 mm）を撮り、2 枚続けて角が 5 px 以内のものだけを採用し、OpenCV で `K`・`k1`・`k2` を求めた（接線の歪みと `k3` は 0 に固定）。1 枚の再投影誤差が 1 px を超える写真は除いた。`config/locator.yaml` の `camera_K`・`camera_dist` に書いた。撮る道具と写真は `.briefs/real-2026-11-18/calib/`（git の外）。

## `WP-DEMO-01` 金具認識のリアルタイム表示（本番外の道具）

**読む節**: [-demo.md](DetailedDesign-demo.md) 全部、[-names.md](DetailedDesign-names.md) §5・§6。

| やること | 中身 |
| --- | --- |
| 検出 | `detector.py` に `detect_with_boxes` を足し、`detect` をそれの最初の 2 つを返す形にする（`detect` の結果は変えない） |
| 純関数 | `demo_view.py`（[-demo.md](DetailedDesign-demo.md) §2） |
| つなぐ | `lug_demo.py`（§1・§3）と、`setup.py` の `lug_demo` |
| Docker | `cv2.imshow` がコンテナから X に出せるよう、要る apt パッケージと、画面の無いところで画面ありの経路を試すための `xvfb` を `docker/Dockerfile` に足す。**OpenCV の wheel は 1 つだけにする**（`opencv-python-headless` が並ぶと `imshow` が黙って動かない）。足したものをパケットの報告に書く |
| 試験 | `tests/test_demo_view.py`・`tests/test_lug_demo.py`（下の表）。偽の検出器とメモリの中のコマで回す。**学習済みモデルは使わない**（`main` を通す試験では `Detector` を偽物に差し替え、SHA-256 の照合に当てない）。**時間に頼る試験を作らない**（実時間の待ちではなく、偽の検出器が呼ばれるたびに入力へコマを足す形で捨て方を確かめる） |

**受け入れ条件**:

```bash
docker build -t ss-system:dev -f docker/Dockerfile .
docker run --rm -v "$PWD":/ws ss-system:dev bash scripts/test.sh          # 0 で終わる（今までの試験も通る）
# 合成のフォルダを --headless で回す（モデルがあるときだけ。行が 3 行出て 0 で終わる）
docker run --rm -v "$PWD":/ws ss-system:dev bash -c \
  "cd /ws/ss_ws && colcon build && . install/setup.bash && cd /ws && \
   mkdir -p .briefs/tmp/demo && python3 -c 'import cv2,numpy as n; [cv2.imwrite(f\".briefs/tmp/demo/{i}.png\", n.zeros((480,640,3),n.uint8)) for i in range(3)]' && \
   ros2 run ss_locator lug_demo --source .briefs/tmp/demo --headless"
# 画面ありの経路（Xvfb の上で。モデルがあるときだけ。0 で終わる）
docker run --rm -v "$PWD":/ws ss-system:dev bash -c \
  "cd /ws/ss_ws && colcon build && . install/setup.bash && cd /ws && \
   xvfb-run -a ros2 run ss_locator lug_demo --source .briefs/tmp/demo --max-frames 3"
docker run --rm ss-system:dev python3 -c \
  "import cv2; assert 'GTK' in cv2.getBuildInformation() or 'QT' in cv2.getBuildInformation().upper()"
docker run --rm ss-system:dev bash -c "python3 -m pip list 2>/dev/null | grep -ci '^opencv'"   # 1
```

**モデルが要る 2 つのコマンドは、実装管理担当が回す**（`model/` は git に入らず、エージェントの worktree には無い。`model/lug_v3_s.pt` を `model_sha256` と照合して置いてから）。

| 試験 | 確かめること |
| --- | --- |
| `test_fit_to_canvas_sizes` | 640×480 → 倍率 1.5・余白 x 160 ／ 1920×1080 → 倍率 2/3・余白なし ／ 1280×720 → そのまま ／ 縦長 720×1280 → 余白 x。どれも出力は 1280×720 |
| `test_fit_to_canvas_keeps_aspect` | 入力に描いた正方形が、出力でも縦横の差 1 px 以内の正方形 |
| `test_draw_lugs_does_not_modify_input` | `draw_lugs` は渡した `canvas` を書き換えない。金具 0 個でも描ける |
| `test_draw_lugs_draws_marks` | 一様な灰色の `canvas` に金具 1 個を描くと、枠の辺の上・キーポイント 4 点の位置・左上の `info` の領域の画素が入力と違う（**何も描かずに写しを返す変異を落とす**） |
| `test_latest_frame_keeps_newest` | `put` を 1・2・3 の順 → `take` は 3、`dropped` は 2。空の `take` は `timeout_s` 後に `None`。`close` 後は `None` |
| `test_run_demo_skips_stale_frames` | 偽の検出器が呼ばれるたびに入力へコマを 3 つ足す形で、推定したコマの通し番号が増える一方で飛びがあり（推定したのは足した 3 つのうち最後のもの）、`dropped` が 0 より大きい |
| `test_run_demo_draws_on_inferred_frame` | 偽の検出器が受け取ったコマと、`show` に渡った画像の下地（描いていない部分）が同じコマ |
| `test_folder_source_in_order_no_drop` | フォルダの画像（大文字の拡張子・画像でないファイルを混ぜる）を名前順に全部推定し、画像でないものは読まない。`dropped` は 0 |
| `test_conf_reaches_detector` | `main` に `--conf 0.6` を渡すと `Detector` の `conf` が 0.6。渡さないと `locator.yaml` の `detect_conf` と同じ |
| `test_main_writes_no_files` | 一時ディレクトリを作業場所にしてフォルダを `--headless` で回すと、一時ディレクトリにも入力のフォルダにも新しいファイルができない |
| `test_detect_with_boxes_matches_detect` | 偽の YOLO の結果で、`detect` の結果が `detect_with_boxes` の最初の 2 つと同じ。検出 0 個で枠は (0,4) |

## `WP-DEMO-02` 金具認識のリアルタイム表示の起動スクリプト

**読む節**: [-demo.md](DetailedDesign-demo.md) §4・§4.1、[-names.md](DetailedDesign-names.md) §6。

| やること | 中身 |
| --- | --- |
| スクリプト | `scripts/demo.sh`（実行権限を付ける） |
| 試験 | `ss_ws/src/ss_locator/tests/test_demo_script.py`。`--dry-run` で `subprocess` から呼び、出た引数を確かめる（下の表）。**`docker` も `xhost` も呼ばない**ので、コンテナの中の `scripts/test.sh` で回る。`/dev/video<N>` の有無はスクリプトの外から差し替えられるようにする（環境変数 `SS_DEMO_DEV_DIR`。既定 `/dev`）。この名前は試験のためだけのもの |

**受け入れ条件**:

```bash
docker run --rm -v "$PWD":/ws ss-system:dev bash scripts/test.sh   # 0 で終わる
bash -n scripts/demo.sh && scripts/demo.sh --dry-run --source usb:0 --headless   # 引数が出て 0 で終わる
# 実装管理担当がホストで（モデルを置いて）: 
scripts/demo.sh --source <金具の写っていない画像フォルダ> --headless --max-frames 2   # 2 行出て 0 で終わる
```

| 試験 | 確かめること |
| --- | --- |
| `test_default_source_usb0` | `--source` が無いと `--source usb:0` と `--device /dev/video0` が付く |
| `test_usb_device_index` | `--source usb:2` で `--device /dev/video2`。`/dev/video2` が無いと 1 で終わり、標準出力に `docker run` の引数が出ない |
| `test_folder_mounted_readonly` | 一時フォルダを相対パスで渡すと、その絶対パスが `/input` に `:ro` で mount され、`--source /input` になる。`--device` は付かない |
| `test_video_file_mounts_parent` | ファイルを渡すと親が `/input` に mount され、`--source /input/<ファイル名>` になる |
| `test_missing_path_fails` | 在らないパスで 1 で終わる |
| `test_headless_has_no_display` | `--headless` で `DISPLAY`・`/tmp/.X11-unix` が付かず、`--headless` は `lug_demo` に渡る。付けないと両方付く |
| `test_args_passed_through` | `--conf 0.4 --max-frames 3` がそのまま `lug_demo` に渡り、`--dry-run` は渡らない |
| `test_repo_root_from_anywhere` | 別のフォルダを作業場所にして呼んでも、`/ws` に mount されるのはリポジトリ直下 |

## `WP-DEMO-03` 金具認識のリアルタイム表示に速さと入力の解像度を出す

**読む節**: [-demo.md](DetailedDesign-demo.md) §2・§3、[-names.md](DetailedDesign-names.md) §6。

| やること | 中身 |
| --- | --- |
| 純関数 | `demo_view.py` に `RateMeter` を足し、`LatestFrame` に `received` を足す |
| つなぐ | `lug_demo.py` の `run_demo` に `clock` を足し、左上の行と `show` に渡す結果に速さと解像度を足す。USB・動画の入力に `received` を持たせる |
| 試験 | `tests/test_demo_view.py`・`tests/test_lug_demo.py` に足す（下の表）。**時計は差し替え、実時間で待たない** |

**受け入れ条件**: `docker run --rm -v "$PWD":/ws ss-system:dev bash scripts/test.sh` が 0 で終わる（今までの試験も通る）。実装管理担当がホストで `scripts/demo.sh --source <画像フォルダ> --headless --max-frames 2` を回し、行の形が変わっていないこと。

| 試験 | 確かめること |
| --- | --- |
| `test_rate_meter` | 0.1 秒おきに `tick` すると、1 秒たつまで `None`、そのあと 10.0（±0.5）。`tick` を止めると 1 秒後に 0 |
| `test_latest_frame_counts_received` | `put` を 3 回 → `received` は 3（`take` しても減らない） |
| `test_run_demo_reports_rates` | 偽の時計（推定のたびに 0.25 秒進む）と、推定のたびに入力へ 3 コマ足す偽の検出器で、十分回したあとの結果の `fps` が 4.0（±0.5）、`in_fps` が 12.0（±1） |
| `test_run_demo_reports_src_size` | 640×480 のコマで `src_size` が (640, 480)、左上の行に `src: 640x480` がある（`draw_lugs` に渡った `info` で確かめる） |
| `test_folder_has_no_input_rate` | フォルダの入力で `in_fps` が `None`、左上の行が `in fps: -` |

## `WP-DEMO-04` 展示用の金具認識の表示（demo_v2）

**読む節**: [-demo2.md](DetailedDesign-demo2.md) 全部、[-demo.md](DetailedDesign-demo.md) §2（使い回す純関数）、[-names.md](DetailedDesign-names.md) §6・§6.1。

| やること | 中身 |
| --- | --- |
| 純関数 | `ss_locator/demo2/core.py`（[-demo2.md](DetailedDesign-demo2.md) §2） |
| サーバとつなぐ層 | `ss_locator/demo2/server.py`・`__main__.py`・`__init__.py`（§1・§3・§6.1）。**ROS 2 を読み込まない** |
| 画面 | `ss_locator/demo2/web/`（§5）。**外から何も読み込まない**（CDN・Web フォントを使わない） |
| 起動 | `scripts/demo2.sh`（実行権限）・`scripts/demo2.ps1`・`demo2/requirements.txt`（§6.3）。`.gitignore` に `.venv-demo2/` |
| スライドの置き場 | `demo2/slides/slides.yaml` は**文だけのスライド 1 枚の見本**にする（中身は実装管理担当が入れる） |
| 試験 | `tests/test_demo2_core.py`・`tests/test_demo2_server.py`（下の表）。偽の検出器とメモリの中のコマ。**学習済みモデルを使わない。時間に頼る試験を作らない**（待つのは「条件が満たされるまで、上限つきで」だけ） |

**受け入れ条件**:

```bash
docker run --rm -v "$PWD":/ws ss-system:dev bash scripts/test.sh     # 0 で終わる（今までの試験も通る）
bash -n scripts/demo2.sh
# 実装管理担当がホストで（モデルを置いて。Windows は試作の venv、Linux は scripts/demo2.sh --setup）:
#   python -m ss_locator.demo2 --source <動画> を起こし、ブラウザで映像が滑らかに動き、枠が重なり、スライドが送られること
#   curl -s 127.0.0.1:8765/api/state で video_fps が入力の速さに近く、infer_fps がそれより小さいこと
```

| 試験 | 確かめること |
| --- | --- |
| `test_to_source_norm_roundtrip` | 640×480 のコマを `fit_to_canvas` した上の点を戻すと元のコマの割合に一致（±0.002）。1920×1080・縦長も |
| `test_make_result_is_json` | `json.dumps` が通る（numpy の型が残らない）。金具 0 個で `lugs` が空 |
| `test_load_slides_skips_bad` | 無いファイル・知らない拡張子・`../x.jpg`・絶対パスは飛ばして `warnings` に出る。`seconds` の既定（画像は `interval_s`、動画は `None`）。`slides.yaml` が無い・壊れているときは空の一覧と理由 |
| `test_resolve_media_stays_inside` | `..`・絶対パス・区切りの混じった名前・知らない拡張子は `None` |
| `test_browser_command` | Windows で `msedge` があれば `--kiosk` と URL が入る。Linux で `chromium` だけあれば `--app=<url>`。何も無ければ `None` |
| `test_video_gets_every_frame` | **認識が遅くても（偽の検出器が呼ばれるたびに入力へ 3 コマ足す）、`FrameHub` の通し番号は入力のコマ数だけ進み、検出器の呼ばれた数はそれより少ない** |
| `test_infer_takes_newest` | 偽の検出器が受け取ったコマが、そのときの最新のコマ |
| `test_result_in_source_coords` | 640×480 のコマに、偽の検出器がキャンバスの決まった点を返すと、`/api/state` の `kpts` が元のコマの割合 |
| `test_http_state_and_slides` | `port=0` で立てて `/api/state`（鍵が §3 のとおり）・`/api/slides`・`/`（HTML）が 200。`POST` は 405 |
| `test_http_slides_no_escape` | `/slides/../<外のファイル>`（`%2e%2e` も）は 404。`Range: bytes=10-19` で 206・10 バイト・`Content-Range` が合う |
| `test_http_stream_sends_jpeg` | `/stream.mjpg` の最初の部分に境界と JPEG の先頭（`FF D8`）がある |
| `test_conf_reaches_detector` | `main` に `--conf 0.6` で `Detector` の `conf` が 0.6。渡さないと `locator.yaml` の `detect_conf` |
| `test_no_ros_import` | 別のプロセスで `import ss_locator.demo2.server` したあと、`rclpy`・`ament_index_python` が `sys.modules` に無い |
| `test_writes_no_files` | 作業場所を一時ディレクトリにして、動画の入力で数コマ回しても新しいファイルができない |

## `WP-TEST-01` 依頼を手で試す道具

**状態: 2026-11-15 案。2026-11-17 に [Spec-tester.md](../spec/Spec-tester.md) §3 が決まり、口の版 2 に合わせた。着手できる。**

**読む節**: [-tester.md](DetailedDesign-tester.md) 全部、[-locate.md](DetailedDesign-locate.md) §1〜§4、[-names.md](DetailedDesign-names.md) §3・§8。

| やること | 中身 |
| --- | --- |
| 純関数 | `locate_view.py`（[-tester.md](DetailedDesign-tester.md) §2・§4〜§6） |
| つなぐ | `locate_cli.py`（§3）と、`setup.py` の `locate_cli` |
| 変えないもの | `locator_node.py`・`locate_core.py`・`ss_msgs`。**`locate_cli.py` は `locator_node`・`locate_core` を読み込まない**（口だけを使う） |
| 試験 | `tests/test_locate_view.py`（ROS 2 なし）・`tests/test_locate_cli.py`（`use_fakes` の `locator_node` を同じプロセスで起こして相手にする）。**確認の入力と Ctrl+C は、`run_cli` に渡す関数・印で差し替える**（端末と実際のシグナルに頼らない） |

**受け入れ条件**:

```bash
docker run --rm -v "$PWD":/ws ss-system:dev bash scripts/test.sh          # 0 で終わる（今までの試験も通る）
# 実装管理担当が手で。1 つ目の端末:
ros2 run ss_locator locator_node --ros-args -p use_fakes:=true
# 2 つ目の端末（同じコンテナ）:
ros2 run ss_locator locate_cli --status                                   # 状態が 1 行出て 0
ros2 run ss_locator locate_cli --plot .briefs/tmp/top.png --json .briefs/tmp/result.json
                                                                          # 確認に y → 段・表・後片付けの完了が出て 0。図と JSON ができる
```

| 試験 | 確かめること |
| --- | --- |
| `test_goal_from_args_defaults` | 引数なしで開始 −π・幅 2π・距離 0・制限時間 120 |
| `test_goal_from_args_degrees` | `--from-deg 170 --span-deg 40` で開始が rad の 170°・幅が rad の 40°。`--from-deg 270` は −90° に直る |
| `test_goal_from_args_rejects` | 幅 0・幅 361・距離 −1・制限時間 0 のそれぞれで誤りになる |
| `test_format_result_table` | 盤 2 面の結果で、行が 2 つ、方位・距離が中心から計算した値、角度が度、`reason` の名前が出る |
| `test_format_result_unknown_yaw` | `yaw_std_deg` が 90 の盤の向きσ が `不明`。`front_known` が false の正面は `-` |
| `test_format_result_empty` | 盤 0 面で、表の代わりに理由の説明と `reason` の名前が出る。知らない `reason` でも落ちない |
| `test_format_seen_ranges` | 見た範囲が 2 つのとき両方出る。無ければ `なし` |
| `test_draw_top_view_axes` | 機体の前 3 m の盤だけを描くと、画像の上半分の中央の列の近くの画素が変わり、下半分は盤なしの図と同じ。**左 3 m の盤は左半分**（左右を逆にする変異を落とす） |
| `test_draw_top_view_base_edge` | 基準の辺の中点の画素が、反対の辺の中点より太く描かれている（盤を 180° 回すと入れ替わる） |
| `test_result_to_dict_keeps_values` | 書き出した盤の値が、渡した値と同じ（丸めない） |
| `test_cli_completes` | 偽の hve のノードを相手に `--yes` で回すと、段 → 表 → 後片付けの完了の順に出て 0。**後片付けの完了の行は表より後** |
| `test_cli_confirm_no_sends_nothing` | 確認に `n` と答えると 0 で終わり、ノードの `phase` が `IDLE` のまま（依頼が届いていない） |
| `test_cli_cancel_waits_cleanup` | 途中で取り消しの印を立てると、結果の `reason` が `canceled` で、**後片付けの完了を出してから** 0 で終わる |
| `test_cli_second_interrupt` | 取り消しの印を 2 回立てると、待たずに 130 で終わる |
| `test_cli_version_mismatch` | 状態の `interface_version` が `"2"` でないと 3 で終わり、依頼を出さない |
| `test_cli_cleanup_wait_from_limit` | 後片付けの完了を待つ上限が、結果の `cleanup_limit_s` ＋ `--cleanup-margin-s` で決まる（`cleanup_limit_s` を変えると待つ時間が変わる。偽の時計か、待つ時間を返す純関数で縛る） |
| `test_format_result_v2_reasons` | 盤 0 面で `ceiling_unknown`・`camera_pose_unknown` のそれぞれに、名前と説明が出る |
| `test_cli_no_server` | ノードが無いと、`--wait-s` のあと 3 で終わり、依頼を出さない |
| `test_cli_busy` | 別の依頼の最中に起こすと 4 で終わる |
| `test_cli_status_only` | `--status` で状態を出して 0。依頼を出さない |
| `test_cli_ignores_other_cleanup` | 依頼の ID が違う `cleanup_done` が先に届いても、それで終わらない |
| `test_cli_writes_plot_and_json` | `--plot`・`--json` のファイルができ、PNG が 800×800、JSON の `reason` が結果と同じ。付けなければファイルができない |

**変異チェック（実装管理担当が自分で回す）**: (1) `locate_cli.py` で確認に `n` でも依頼を送る、(2) 取り消したあと後片付けの完了を待たずに終わる、(3) `cleanup_done` の依頼の ID を照らさない、(4) `locate_view.py` で度を rad に直さない、(5) 図の左右を逆にする、(6) `cleanup_limit_s` を無視して固定の時間で待つ、(7) 版の照合を `"1"` に戻す、のそれぞれで試験が落ちること。

## `WP-EST-04` 四隅が写らない盤と背中合わせの盤を組む

**状態: 2026-11-18 案（同日に前提を見直して書き直した。最初の「中心が向こう側のものだけ」は取りやめ）。**[Spec.md](../spec/Spec.md) §1.1「背中合わせの盤」「奥行き」・§1.2「吊り金具の数」「金具の取り付け角」。**口（`ss_msgs`）は変えない**（`depth_measured` は `WP-LOC-04`。値は中で求めておき、口には出さない）。

**読む節**: [-core.md](DetailedDesign-core.md) §4・§4.1、[-names.md](DetailedDesign-names.md) §3（`two_lug_*`・`back_to_back_*`・`panel_depth_*`・`merge_tol_m` のパラメータ 11 個）。

| やること | 中身 |
| --- | --- |
| 純関数 | `panels.py` に、[-core.md](DetailedDesign-core.md) §4.1 の 1〜4（かけらを作る・金具 2 個の組・継ぎ目のわな・背中合わせのまとめ）と、盤 → `PanelTop` と同じキーの dict（`depth_measured` も入れてよい。口に出すときに捨てる）。**`assemble.py` は変えない** |
| 呼び出し | `locate_core.py` の `assemble.assemble` の結果を `PanelTop` にしている所で、§4.1 の結果を返す盤にする。そのあと `filter_panels` |
| パラメータ | 11 個を `locator_node`・`config/locator.yaml` に足し、`locate_core` まで渡す |
| 試験 | 下の表 |

**合成データ（`proto_9265d2d.json`）での比べは要らない。**試作の合成データは「金具は前側 2 個だけのことが多い・背中合わせは 2 面に分けて返す」という前の前提で作られており、新しい規則の正しさを測れない（真値の入った試作のリポジトリはこの PC に無い）。正しさは下の作った場面の試験と、実機の模擬天板で確かめる。

| 試験 | 確かめること |
| --- | --- |
| `test_two_lug_near_edge` | 機体の前 2 m に、間隔 0.53 m・輪の向きが向こう側の中心を向く 2 個 → 盤 1 面。中心の左右が 2 個の中点、前後が `mid + n × (奥行き/2 − LUG_INSET)`、幅 0.53 + 2×`LUG_INSET`、奥行き 0.86、奥行きを測ったか false、`lugs` 2、`front_known` false |
| `test_two_lug_far_edge` | 同じ 2 個で、輪の向きが手前の中心を向く → 盤 1 面で、中心は金具の線より手前（機体側） |
| `test_two_lug_spacing_gate` | 間隔 0.45 m・0.85 m では盤にならない。0.5 m・0.8 m ちょうどはなる |
| `test_two_lug_skewed_rings` | 輪の向きを 40° と 63° にずらした 2 個（実機の模擬天板の値）でも、広がる側が変わらない |
| `test_two_lug_real_mock` | 実機の模擬天板の 2 個（金具 A: p=(1.751, 1.370)・axis 139.0°・s_axis 4.0・conf 0.94、金具 B: p=(1.834, 0.847)・axis 36.0°・s_axis 3.1・conf 0.87、s_pos 0.003）で盤 1 面。幅 ≈ 0.665 m、奥行き 0.86 |
| `test_back_to_back_rect_rect` | 背中合わせの 2 面（各 4 個・奥行き 0.9 m・継ぎ目 0.135 m）→ 盤 1 面。奥行き ≈ 1.8 m、`lugs` 8、奥行きを測ったか true |
| `test_back_to_back_pair_pair_outer` | 2 面の外側の列だけ（手前の 2 個と奥の 2 個。輪はそれぞれ内側を向く。列の間 1.665 m）→ 盤 1 面（`k` = 2 の 2 面）。奥行き ≈ 1.8 m、奥行きを測ったか true |
| `test_single_face_from_two_pairs` | 1 面の 4 個で、試作の組み立てが組めない（輪の向きをずらす）→ 金具 2 個の組 2 つがまとまって盤 1 面（`k` = 2 の 1 面）。奥行きを測ったか true、`lugs` 4 |
| `test_back_to_back_one_full` | 手前の面は 4 個、奥の面は奥の列の 2 個だけ（輪は手前を向く）→ 盤 1 面（`k` = 1）。奥行きを測ったか true |
| `test_back_to_back_seam_only` | 継ぎ目の 2 列（4 個）だけ → 盤 1 面。奥行き ≈ 2 × 0.86、測っていない列 2 本、`pos_std_m` に `two_lug_depth_std_m` が 2 本分入る |
| `test_back_to_back_rect_pair` | 手前の面は 4 個、奥の面は継ぎ目側の 2 個だけ → 盤 1 面。手前の端は測った、奥の端は測っていない |
| `test_seam_diagonal_four` | 継ぎ目の 4 個で、列をまたぐ斜めの組（約 0.55 m）が選ばれない（交わる斜めを捨てる。確信度を斜めの方が高くしても） |
| `test_seam_diagonal_three` | 継ぎ目の 3 個（片方の列は 2 個、もう片方は 1 個）で、直角の組が選ばれる |
| `test_back_to_back_gates` | 向きの差 15°・継ぎ目 0.4 m・重なり 30%・`k` = 2 で列の間 1.1 m（1 面にも 2 面にも合わない）のそれぞれで、まとめない |
| `test_single_rect_unchanged` | 1 面だけの 4 個の盤は、今までと同じ値（中心・向き・幅・奥行き・`pos_std_m`・`yaw_std_deg`） |
| `test_side_by_side_row` | 横に並んだ盤 3 面（金具の間隔 0.6 m・隣の盤の金具まで 0.135 m）の手前の列だけ（6 個）に、金具ごとに標準偏差 2 cm の誤差を足す。乱数の種を決めて 200 回 → 毎回 3 面（1 cm でも、線から離れている確かめだけでは 200 回中 1 回落ちた） |
| `test_two_lug_between` | 2 個の線分の途中に別の金具があれば組にしない |
| `test_two_lug_pick_by_conf` | 同じ金具を 2 つの組に使わない |
| 既存 | 試作との一致の試験（`assemble`）は直さずに通る。`locate_core`・ノードの試験で、金具 2 個の盤の値が変わったものは新しい値に直す（**何を直したかを報告に列挙する**） |

**変異チェック（実装管理担当が自分で回す）**: (1) 間隔の判定を外す、(2) 広がる側の符号を逆にする、(3) `locate_core` でまとめる手順を呼ばない（**本番の経路を縛る**）、(4) 継ぎ目のわなの ① で「`k`・`l` が線から離れている」の確かめを外す（`test_side_by_side_row` が落ちる。① 全体を外しても、4 個の斜めは ② でも捨てられるので試験は落ちない。2026-11-18 MuseEmber の指摘）、(5) まとめる条件 (iii)（向かい合うのは測った列どうし）を外す、(6) `k` の数え方で金具 2 個の組の広がる側を見ない（常に 0 とする）、のそれぞれで試験が落ちること。

## `WP-CAL-02` カメラの取り付けと、角度のずれの校正の道具

**状態: 済み（2026-11-18 マージ。DeepAI Code の Muse Ember・差し戻し 1 回（`--from` で `--fit-height` が効かない・高さを出さない）。試験 237 件。模擬天板の観測 5 枚を `--from` で当てはめ、δθ −2.61°・δψ −5.44°・φ +4.08°・差の平均 1.9 cm（実装管理担当の別の当てはめと一致）。`--fit-height` で高さ 1.826 m（実測 1.82 m））。**[Spec.md](../spec/Spec.md) §1.2「カメラの位置・内部パラメータの出どころ」（2026-11-18 ユーザー決定）。当てはめの試験は合成と当てはめが同じ `camera_T` を使うので、式の符号は幾何の試験だけが縛る。`--poses` の先頭が負なら `--poses=-10:25,…` と書く。**口（`ss_msgs`）は変えない。**

**読む節**: [-core.md](DetailedDesign-core.md) §2・§2.1、[-names.md](DetailedDesign-names.md) §5（`camera_*`）・§11。

| やること | 中身 |
| --- | --- |
| 式 | `geometry.camera_T` に `optical_offset_m`・`pitch_offset_rad`・`yaw_offset_rad`・`roll_rad` を足す（[-core.md](DetailedDesign-core.md) §2 の式。**既定 0 で今までと同じ値**）。ずれは `camera_T` の中で足す（呼び出し側で足さない） |
| ノード | `locator_node` の本物の道（`_camera_parameters`）で、新しい 4 つのパラメータを `camera_T` に渡す。パラメータを宣言し、`config/locator.yaml` に [-names.md](DetailedDesign-names.md) §5 の既定値（`camera_forward_offset_m` 0.08・`camera_optical_offset_m` 0.06・`camera_height_offset_m` 1.82・ずれ 3 つ）を書く。**ノードの宣言の既定値は 0 のまま**（偽の道の試験を変えない） |
| 純関数 | `mount_fit.py`（[-core.md](DetailedDesign-core.md) §2.1 の 2） |
| 道具 | `mount_calib.py`（§2.1 の 1・3。引数は [-names.md](DetailedDesign-names.md) §11）。カメラは `HveCamera`、検出は `Detector` を使う。試験で偽物に差し替えられる形にする。終わり方: 当てはめた → 0、向きが分からず動かさなかった・金具が 2 個に割り当たらなかった → 0 以外 |
| 試験 | 下の表。**学習済みモデルとカメラは使わない**（偽の検出器・偽のカメラ）。時間に頼る試験を作らない |

| 試験 | 確かめること |
| --- | --- |
| `test_camera_T_defaults_unchanged` | 新しい引数がすべて 0 なら、今までの `camera_T` と同じ行列 |
| `test_camera_T_optical_offset` | `optical_offset_m` = b で光学中心が `b f` だけ動く（見下ろし 0° と 30° で） |
| `test_camera_T_roll` | φ = +5° で、光学中心は動かず、カメラの右（x）が下へ回る。φ = 0 とは画像の中心の光線が同じ |
| `test_camera_T_offsets_add` | δψ・δθ は、応答の角度に足したのと同じ行列 |
| `test_fit_recovers_offsets` | 決めたずれ（δθ −2.6°・δψ −5.4°・φ +4.1°）で金具 2〜3 個を 5 つの向きから射影した画素 → 当てはめで 0.05° 以内に戻る（雑音なし）。画素に標準偏差 0.5 px の雑音（種を固定）→ 0.3° 以内 |
| `test_fit_assignment` | 観測の並びを入れ替えても、ずれが ±8°（ヨー）・±5°（ピッチ）あっても、正しい金具に割り当たる |
| `test_fit_fixed_height` | 既定では高さを動かさない。`fit_height=True` で高さも戻る（雑音なし） |
| `test_fit_too_few` | 測った金具が 1 個・観測が 2 つ未満なら、わけを示す例外 |
| `test_calib_offline` | `--from` で `observations.json` だけから当てはめ、値と 3 行の yaml を出して 0 で終わる（モデルを読まない） |
| `test_calib_pose_unknown` | 偽のカメラの向きが分からない → `point` を 1 度も呼ばずに 0 以外 |
| `test_calib_restores` | 偽のカメラで撮り終えたら、撮る前の向きへ `point` してから `release` する。途中で `taken_over` → それ以上 `point` しない |
| `test_node_real_path_uses_camera_T`（直す） | 本物の道で、新しい 4 つのパラメータ（0 でない値）が `camera_T` に渡る（**本番の経路を縛る**） |

**受け入れ条件**:

```bash
docker build -t ss-system:dev -f docker/Dockerfile .
docker run --rm -v "$PWD":/ws ss-system:dev bash scripts/test.sh          # 0 で終わる（今までの試験も通る）
```

**実装管理担当が回すもの**: 2026-11-18 の模擬天板の観測（金具の画素とヘッダの向き 5 枚分）を `observations.json` にして `--from` で当てはめ、δθ ≈ −2.6°・δψ ≈ −5.4°・φ ≈ +4.1°・差の平均 ≈ 2 cm になること。

**変異チェック（実装管理担当が自分で回す）**: (1) `camera_T` で φ の符号を逆にする、(2) `b f` を足さない、(3) ノードで新しいパラメータを `camera_T` に渡さない（**本番の経路を縛る**）、(4) 割り当て直しをしない、のそれぞれで試験が落ちること。

## `WP-CAL-03` 校正の道具で外れた検出を捨てる

**状態: 済み（2026-11-18 マージ。Muse Ember・追加 1 回（金具が写らない観測で落ちる）。試験 247 件。実装者が cauchy の損失を足した（[-core.md](DetailedDesign-core.md) §2.1）。実機の 3 回分の観測を `--from` で当てはめ、外れの無い回は前と同じ値、誤検出（画像の上端・金具から約 3 m）だけが外れた。`--from` ではコマンドラインの `--reject-m`（既定 0.3）が json の値より優先する）**（ユーザーが着手を指示）。2026-11-18 に実機で `mount_calib` を動かしたとき、画像の上端の誤検出 1 個（金具から 1 m 以上離れた点に下りる）で当てはめが崩れた（ロール −19.9°・差の平均 0.39 m。手で除くと 0.07 m）。

**読む節**: [-core.md](DetailedDesign-core.md) §2.1 の 2・3、[-names.md](DetailedDesign-names.md) §11（`--reject-m`）。

| やること | 中身 |
| --- | --- |
| 純関数 | `mount_fit.fit_mount_offsets` に `reject_m`（既定 0.3）を足す。格子の差は金具 1 個につき `reject_m` で頭打ち。当てはめ → 遠い検出を外す → 当てはめ直し、を外すものが無くなるまで。結果に外した検出（観測の番号・画素・差）を入れる。外したあと、割り当たる測った金具が 2 個未満なら `FitError` |
| 道具 | `--reject-m` を足して渡す。`report` で外した検出を 1 行ずつ出す。観測ごとの `n` は使った検出の数 |
| 試験 | 下の表 |

| 試験 | 確かめること |
| --- | --- |
| `test_fit_rejects_outlier` | `test_fit_recovers_offsets` と同じ合成の観測に、どの金具からも 1 m 以上離れた点に下りる画素を 1 個足しても、0.05° 以内に戻り、外した検出にその 1 個だけが入る |
| `test_fit_rejects_outlier_grid` | 外れた検出が格子の始める値を引っぱる場面（遠くに下りる画素を数個）でも戻る（頭打ちを外すと落ちる） |
| `test_fit_keeps_inliers` | 雑音 0.5 px だけのときは 1 個も外さない |
| `test_fit_too_few_after_reject` | 外した結果、割り当たる金具が 1 個になると `FitError` |
| `test_calib_real_mock_outlier` | 2026-11-18 の実機の観測（下の数値）を `--from` で当てはめ、(340, 110) が外され、ヨー −1.5°・ロール +3.2° 付近（±0.3°）になり 0 で終わる |

`test_calib_real_mock_outlier` の観測（`top_height_m` 0.78、`lift_height_m` 0、金具 (1.989, 0.575)・(1.989, 1.095)、取り付けは `locator.yaml` の `camera_K`・`camera_dist`・`camera_forward_offset_m` 0.08・`camera_optical_offset_m` 0.06・`camera_height_offset_m` 1.82。向きは度で、ヨー・ピッチ・画素）:
`0.0, 25.0, (170, 609)`／`13.5, 25.0, (258, 529) (591, 547) (340, 110)`／`23.1, 25.0, (449, 503) (777, 539)`／`35.7, 25.0, (752, 482) (1088, 550)`／`46.7, 25.0, (1075, 489)`／`24.1, 20.0, (492, 578) (820, 616)`／`23.5, 30.0, (465, 375) (790, 416)`。
（画素は丸めた値。実装管理担当が丸める前の値で当てはめると、外したあとピッチ −3.68°・ヨー −1.48°・ロール +3.20°・差の平均 0.072 m。ピッチは向きで変わるので試験では縛らない）

**受け入れ条件**: `docker run --rm -v "$PWD":/ws ss-system:dev bash scripts/test.sh` が 0 で終わる。

**変異チェック（実装管理担当が自分で回す）**: (1) 外す処理を呼ばない、(2) 格子の頭打ちを外す、(3) 道具が `--reject-m` を渡さない（既定と違う値で縛る）、のそれぞれで試験が落ちること。

## `WP-LOC-08` リング面の向きの標準偏差に下限を持たせる

**状態: 2026-12-13 案。fk-system の依頼（fk のユーザー決定。fk `feat/panel-5pt` の `63ace29`）。期限つきの例外のもとで実装管理担当が受けた。**口の形・版（`"5"`）は変えない（値の見積もりの直し）。**マージしたらコミットを fk-system に知らせる。**

**経緯**: fk の sim で、同じ金具を何度も見たときの向きのずれが、近い金具ほど `ring_yaw_std_deg` より大きかった（1〜2 m で中央値 5.0°・90% 12.4° に対し申告の中央値 2.2°）。1 枚ごとの見積もり（画素 0.5 px の変化＋取り付け 3°）が小さく、`fuse` で枚数の平方根で縮めているのが見立て。実装管理担当が fk の抜き出し（212 件）で、`hypot(s_axis, F)` の F を 6〜10° で比べ、8° を採った（[-locate.md](DetailedDesign-locate.md) §2.5）。

| やること | 中身 |
| --- | --- |
| `panels.py` | 定数 `RING_YAW_FLOOR_DEG = 8.0`。`_ring_yaw` の読めたときの標準偏差を `math.hypot(s_axis, RING_YAW_FLOOR_DEG)` にする。読めないとき（0・False・90）は変えない |
| 変えないもの | `assemble.py`（`s_axis`・`MOUNT_SIGMA`・組分け）・盤の一覧と `yaw_std_deg`・口の形と版 |

| 試験 | 確かめること |
| --- | --- |
| `test_make_lug_points_ring_yaw`（直す） | `s_axis` 2.0 → `ring_yaw_std_deg` ≈ hypot(2, 8) ≈ 8.25、`s_axis` 15.0 → ≈ 17.0。期待値は数で書く（`RING_YAW_FLOOR_DEG` や `_ring_yaw` から作らない） |
| `test_make_lug_points_ring_yaw_floor` | `s_axis` が 0.5 でも `ring_yaw_std_deg` が 8 以上 |
| `test_node_result_lugs` | ノードの結果の `ring_yaw_std_deg` が下限を含んだ値（**本番の経路**。今の試験がそのまま縛っていればよい） |
| 既存 | 盤の一覧・組分けの試験は変えずに通る |

**変異チェック（実装管理担当が自分で回す）**: (1) 下限を足さない（`s_axis` のまま）、(2) 下限を 3° にする、(3) `hypot` の代わりに `max` にする、のそれぞれで試験が落ちること。

## `WP-LOC-07` 口の版 5（金具ごとのリング面の向き）

**状態: 2026-12-13 案。fk-system の依頼（fk のユーザー決定。fk `feat/panel-5pt` の `9185469` の Spec-open §1.2）。期限つきの例外のもとで実装管理担当が受けた。**fk は別の場所から見た同じ金具を位置（0.08 m 以内）でまとめていて、継ぎ目をはさむ 2 個（50 mm 離れ）を 1 つにしてしまう。向きの差でも見分けるために使う。**マージしたらコミットを fk-system に知らせる。**`WP-LOC-06` とは独立（どちらも `locator_node.py` を触るので、後に入れる方が合わせる）。

**読む節**: [-locate.md](DetailedDesign-locate.md) §2.5（版 5 の 3 行）・§4 の `interface_version`、[-names.md](DetailedDesign-names.md) §9c、`assemble.py`（`lift`・`fuse`・`_update` の `axis`・`s_axis`）。

| やること | 中身 |
| --- | --- |
| 型 | `ss_msgs/msg/LugPoint.msg` の**最後**に `float64 ring_yaw_rad`・`bool ring_yaw_known`・`float32 ring_yaw_std_deg`（この順） |
| `panels.py` | `make_lug_points` の dict に `ring_yaw_rad = radians(axis % 180)`（`[0, π)`）・`ring_yaw_known = True`・`ring_yaw_std_deg = s_axis`。**`axis` が無い・有限でない金具は `ring_yaw_known = False`・`ring_yaw_rad = 0`・`ring_yaw_std_deg = 90`**（今の `lift` では起きないが、黙って 0 を「読めた」にしない） |
| `locator_node.py` | `INTERFACE_VERSION = "5"`。`_make_result` で 3 つを詰める。**dict に鍵が無ければ例外**（版 4 と同じ） |
| `locate_view.py`・`locate_cli.py` | `INTERFACE_VERSION = "5"`。記録の `lugs` に 3 つ（丸めない）。図・表は変えなくてよい |
| 変えないもの | `assemble.py`（`lift`・`fuse`・組分け）・盤の一覧・範囲の決まり・並び順 |

| 試験 | 確かめること |
| --- | --- |
| `test_make_lug_points_ring_yaw` | `axis` 170° → `ring_yaw_rad` ≈ radians(170)、`axis` -10°（など周期の外）→ `[0, π)` に入る。`ring_yaw_std_deg` が `s_axis`・`ring_yaw_known` true |
| `test_make_lug_points_ring_yaw_unknown` | `axis` が None・NaN の金具 → known false・0・90 |
| `test_core_lug_ring_yaw` | `_run_obs_core`（`test_core_result_has_lugs` と同じ観測の注入）で、**継ぎ目をはさむ 2 個（50 mm 離れ、`s_pos` 0.01。幅 600 mm と 1000 mm の盤の中心を向く `axis`）**を 2 枚で拾う場面を回し、`SendResult.lugs` の 2 個が別々に出て、各 `ring_yaw_rad` が注入した向きと 180° 周期で 1° 以内・2 個の差が 30° 以上 |
| `test_lift_ring_yaw` | 既知のカメラ（`test_assemble` の作り方）で、天面の高さ＋`RING_DZ` の水平面に置いたリングの両端を画素に投影して `lift` に通すと、`axis` が置いた向きと 180° 周期で 1° 以内（**画像からの向きが本当に出ている**ことを縛る。今の試験に同じものがあればそれでよい） |
| `test_node_result_lugs` | ノードの結果の 3 欄が `SendResult.lugs` と一致する（**本番の `_make_result` の経路**。版 4 の試験を広げる） |
| `test_node_result_missing_lug_key` | 3 つのどれかが欠けた dict で例外 |
| `test_msgs`・版の試験 | `LugPoint` の欄と型・`"5"`（`"4"` を前提にした試験は直し、**直したものを報告に列挙する**） |
| `test_cli_json_has_lugs` | 記録の `lugs` に 3 つ |

**変異チェック（実装管理担当が自分で回す）**: (1) `_make_result` で `ring_yaw_rad` を詰めない（**本番の経路**）、(2) `make_lug_points` で周期を畳まない（`% 180` を外す）、(3) `ring_yaw_std_deg` に固定値を入れる、(4) 読めない金具を known true にする、(5) ノードの版を `"4"` のままにする、のそれぞれで試験が落ちること。

## `WP-LOC-06` 依頼の処理中も状態を周期どおり出す

**状態: 2026-12-03 案。fk-system の依頼（fk `cf84acf`）。期限つきの例外のもとで実装管理担当が受けた。**口（型・版）は変えない。**マージしたらコミットを fk-system に知らせる。**

**経緯**: fk の sim で、依頼の処理中に状態の `header.stamp` が 2.13 s 空き、fk が `ss_link_lost` で止まった（PC が重く、検出 1 回が 2.68 s）。何もしていない PC では、実物の検出（0.3 s）の間も別スレッドの 200 ms 周期は保たれた（実装管理担当が測った）。混んだ PC で、GIL を持ったスレッドが CPU から外されると、ノードの Python のスレッドが全部止まるのが見立て。今は周期の状態を executor のタイマー（`_on_timer`。`_lock` を持って `locate_core` を回す）が出し、偽のカメラでは検出もタイマーの中で走る。

**読む節**: [-locate.md](DetailedDesign-locate.md) §4、`locator_node.py`（`_on_timer`・`_publish_status`・`_handle_frame`・`_on_captured`・`_frame_events`・`destroy_node`・`main`）、`detector.py`、`fakes.py`（`FakeDetector`）、`hve_camera.py`（`capture`）。

| やること | 中身 |
| --- | --- |
| 状態のスレッド | `LocatorNode` に専用のスレッド（daemon）を持たせ、`status_period_ms` ごとに `/ss/locate/status` を出す。**期限の時刻で回す**（`sleep(period)` を積み重ねてずらさない）。出す中身（`phase`・`goal_id`・`last_reject_reason`）は、小さな専用のロックで守った控えから作り、**ノードの `_lock` も executor も待たない**。控えは今 `_publish_status` が中身を決めている所（`_pending_cleanup` も含め）で更新する。`phase` が変わったときにすぐ出す今の動きは残す。`_on_timer` の「この周期で出していなければ出す」はやめる（周期の分はスレッドだけが出す）。`destroy_node` で止める |
| 検出の子プロセス | 新しい `detect_worker.py`: `multiprocessing` の **spawn**（fork しない）で子を 1 つ起こし、子が起動時に検出器を作る（実物は `Detector`、偽は `FakeDetector`。作り方の引数だけを渡す）。親は `detect(入力)` で入力を送り、結果（キーポイント・確信度）を待つ。**待つ間は GIL を放す**（パイプの受信）。子が死んだ・`detect_timeout_s`（既定 30）を過ぎた → その 1 枚は失敗（今の例外のときと同じ `FrameDone` の失敗）にし、子を起こし直す。`destroy_node` で子を止める（残さない） |
| パラメータ | `detect_in_subprocess`（既定 true。false なら今と同じく同じプロセスで検出）、`detect_timeout_s`。`config/locator.yaml` にも書く。**試験だけで使う** `fake_detect_hold_gil_s`（既定 0）: 偽の検出の中で、GIL を持ったままその秒数止まる（`ctypes.PyDLL(None).usleep` など。PyDLL は呼ぶ間 GIL を放さない） |
| 変えないもの | `locate_core.py`・口（`ss_msgs`）・`_lock` の守り方（状態の控え以外）・検出の結果の中身 |

| 試験 | 確かめること |
| --- | --- |
| `test_node_status_period_under_gil_hold` | 偽で、`fake_detect_hold_gil_s` 1.5・`status_period_ms` 200・`detect_in_subprocess` true で依頼を最後まで回す。受けた状態の `header.stamp` の間隔が、依頼の間ずっと **0.35 s 以下**。結果は今と同じ盤（`completed`） |
| `test_node_status_gap_without_subprocess` | 同じ場面で `detect_in_subprocess` false なら、間隔の最大が **1.0 s 以上**になる（上の試験が症状を捕まえられることの証し） |
| `test_node_status_thread_ignores_lock` | ノードの `_lock` を試験の側で 1.0 s 持ったままでも、状態の間隔が 0.35 s 以下 |
| `test_detect_worker_roundtrip`・`test_detect_worker_restart` | 偽の検出器で、子の結果が同じプロセスの結果と一致する。子を殺すと、その 1 枚は失敗になり、次の 1 枚は起こし直した子で通る |
| `test_detect_worker_timeout` | `detect_timeout_s` を過ぎると失敗で返り、子を起こし直す |
| `test_node_shutdown_stops_worker` | `destroy_node` のあと、子プロセスが残っていない |
| 既存 | 状態の周期・`phase` が変わったときにすぐ出す・`CLEANING` の見せ方の試験がそのまま通る |

**変異チェック（実装管理担当が自分で回す）**: (1) 状態のスレッドで `_lock` を取ってから出す、(2) `detect_in_subprocess` を見ずに常に同じプロセスで検出する、(3) 状態のスレッドを `sleep(period)` の積み重ねでなく、出したあと 1.0 s 待つ、(4) 子が死んだときに起こし直さない、(5) `destroy_node` で子を止めない、のそれぞれで試験が落ちること。

## `WP-LOC-05` 口の版 4

**状態: 2026-12-02 案。fk-system の 3 回目の依頼（fk のユーザー決定。fk `7dc1b23`）。ユーザー承認。**fk の自律測定は、この金具の一覧だけを使う（盤の位置は fk が金具と LiDAR の地図から求める）。**マージしたらコミットを fk-system に知らせる。**

**読む節**: [-locate.md](DetailedDesign-locate.md) §2.2（`lugs`）・§2.5・§4 の `interface_version`、[-names.md](DetailedDesign-names.md) §9b、[-tester.md](DetailedDesign-tester.md) §4〜§6 の「版 4」。

| やること | 中身 |
| --- | --- |
| 型 | `ss_msgs/msg/LugPoint.msg` を作り（§2.5 の順）、`CMakeLists.txt` に足す。`LocatePanels.action` の結果の**最後**に `ss_msgs/LugPoint[] lugs` |
| `panels.py` | `make_lug_points(lugs, azimuth_from_rad, azimuth_span_rad, max_distance_m, top_height_m)`。範囲の決まりは `count_lugs_in_range` と**同じ関数を通す**（範囲の判定を 2 つに書かない。`count_lugs_in_range` は `len(...)` にしてよい）。`ring_height_m = top_height_m + assemble.RING_DZ`・`height_measured = False`・`pos_std_m = s_pos`・`confidence = conf`・`views = n_views`。`confidence` の高い順 |
| `locate_core.py` | `SendResult` の最後に `lugs: tuple = ()`。`_finish` で `make_lug_points` を呼び（`assemble` の金具・依頼の範囲・`_max_distance`・`top_height_default_m`）、`SendResult` に入れる。**どの終わり方でも入れる**（盤と同じ材料から） |
| `locator_node.py` | `INTERFACE_VERSION = "4"`。`_make_result` で `SendResult.lugs` を `LugPoint` に詰める。**dict に要る鍵が無ければ例外**（黙って 0 にしない） |
| `locate_view.py`・`locate_cli.py` | `INTERFACE_VERSION = "4"`。表の下の「拾った吊り金具: N 個」・図の点・記録の `lugs`（[-tester.md](DetailedDesign-tester.md)）。記録の値は丸めない |

| 試験 | 確かめること |
| --- | --- |
| `test_make_lug_points_range` | 範囲の外（方位・距離）の金具は入らず、中のものは入る。`count_lugs_in_range` の数と一致する |
| `test_make_lug_points_fields` | 各欄が `fuse` の値から決まる（`ring_height_m` が高さ＋0.0365・`height_measured` false・`views` が撮影の枚数）。`confidence` の高い順 |
| `test_core_result_has_lugs` | 偽の hve で、**盤に組めない金具（離れた 1 個）を含む場面**を回すと、`SendResult.lugs` にその金具が入り、盤の金具も入る。何枚かで拾った金具は 1 つ（`views` ≥ 2）。位置が置いた金具と数 cm 以内 |
| `test_core_lugs_on_timeout` | 時間切れ・取り消しでも、それまでに拾った金具が入る |
| `test_node_result_lugs` | ノードの結果の `lugs` が、`locate_core` の `SendResult.lugs` と欄ごとに一致する（**本番の `_make_result` の経路**） |
| `test_node_result_missing_lug_key` | 鍵の欠けた金具の dict を `_make_result` に渡すと例外 |
| `test_node_interface_version` | `"4"`（今の `"3"` の試験を直す） |
| `test_format_result_lug_count`・`test_cli_json_has_lugs`・`test_cli_version_mismatch` | 表の 1 行（盤 0 面でも）・記録の `lugs`・版の照合を `"4"` に |
| 既存 | 版 `"3"` を前提にした試験は `"4"` に直す（**直したものを報告に列挙する**）。盤の一覧の試験は変えずに通ること |

**変異チェック（実装管理担当が自分で回す）**: (1) `_finish` で `lugs` を空にする（**本番の経路**）、(2) `make_lug_points` で範囲の判定を外す、(3) `_make_result` で `lugs` を詰めない、(4) ノードの版を `"3"` のままにする、(5) `views` に 1 を入れる、のそれぞれで試験が落ちること。

## `WP-LOC-04` 口の版 3

**状態: 2026-11-18 案。同日 fk-system が承認**（fk `8d4a1b7`）。**マージしたらコミットを fk-system に知らせる**（fk はそのコミット以降の `ss_msgs` で口を作る）。

**読む節**: [-locate.md](DetailedDesign-locate.md) §2.3（`depth_measured`）・`interface_version` の行、[-core.md](DetailedDesign-core.md) §4.1（「奥行きを測ったか」）、[-names.md](DetailedDesign-names.md) §9a、[-tester.md](DetailedDesign-tester.md) の表の「奥行」の行。

| やること | 中身 |
| --- | --- |
| 型 | `ss_msgs/msg/PanelTop.msg` の**最後**に `bool depth_measured` を足す |
| `locator_node.py` | `INTERFACE_VERSION` を `"3"`。`_make_result` で、盤の dict の `depth_measured` を `PanelTop.depth_measured` に入れる。**dict に無ければ例外にする**（黙って true にしない。`panels.make_panel_tops` は必ず入れる） |
| `panels.py` | `to_panel_top`（試験だけが使う）の dict にも `depth_measured: True` を足す（3〜4 個の盤は両方の列を測った） |
| `locate_view.py`・`locate_cli.py` | `INTERFACE_VERSION` を `"3"`。表の「奥行」に `*` と、表の下の 1 行（[-tester.md](DetailedDesign-tester.md)）。`_panel_to_dict` と記録の JSON に `depth_measured` |

| 試験 | 確かめること |
| --- | --- |
| `test_node_interface_version` | `status` の `interface_version` が `"3"`（今の `"2"` の試験を直す） |
| `test_node_result_depth_measured` | 偽の hve で依頼すると、結果の盤の `depth_measured` が、同じ材料で `panels.make_panel_tops` が返す値と一致する（**true の盤と false の盤の両方が出る場面で**。材料に無ければ、`locate_core` の結果を差し替えて作る） |
| `test_node_result_missing_depth_measured` | `depth_measured` の無い盤の dict を `_make_result` に渡すと例外 |
| `test_format_result_depth_mark` | `depth_measured` が false の盤は奥行きのうしろに `*` が付き、表の下に 1 行出る。全部 true なら `*` も 1 行も出ない |
| `test_cli_json_has_depth_measured` | `--json` の記録の盤に `depth_measured` がある |
| `test_cli_version_mismatch` | 本システムが `"2"` を出すと、道具は依頼を送らずに版が合わないと言って終わる（今の試験を `"3"` に合わせて直す） |
| 既存 | 版 `"2"` を前提にした試験は `"3"` に直す（**直したものを報告に列挙する**） |

**変異チェック（実装管理担当が自分で回す）**: (1) `_make_result` で `depth_measured` を常に true にする（**本番の経路を縛る**）、(2) ノードの版を `"2"` のままにする、(3) 表で `depth_measured` を見ない、のそれぞれで試験が落ちること。

## `WP-LOC-03` 口の版 2

**状態: 2026-11-16 案。同日 fk-system が確かめた**（案のとおり）。**マージしたら fk-system に知らせる**（fk はそのコミットの `ss_msgs` を取り込んで照合する）。

**読む節**: [-locate.md](DetailedDesign-locate.md) §2.2・§2.4・§3・§4（「版 2」と書いた所）、[-core.md](DetailedDesign-core.md) §5、[-hve.md](DetailedDesign-hve.md) §4、[-names.md](DetailedDesign-names.md) §3・§9。

| やること | 中身 |
| --- | --- |
| 型 | `LocatePanels.action` の結果に `float32 cleanup_limit_s` を足す |
| `locate_core.py` | 理由 `ceiling_unknown`・`camera_pose_unknown`（受け付けのときと途中の両方。**再起動で撮り直すのをやめる**）。後片付けの上限を距離 ÷ 速さ ＋ `cleanup_margin_s` にし、`SendResult.cleanup_limit_s` に入れる。速さが `None`・0 以下なら `cleanup_timeout_s`。`cleanup_limit_max_s` を超えたら切り詰める |
| `hve_lift_core.py`・`fakes.py` | `LiftState` に速さを入れる。`FakeCamera.restart()` は `pose_known` を false にする |
| `locator_node.py`・`config/locator.yaml` | `cleanup_limit_s` を結果に入れる。`INTERFACE_VERSION` を `"2"`。`cleanup_margin_s` |

| 試験 | 確かめること |
| --- | --- |
| `test_core_ceiling_unknown` | 上昇が `ceiling_unknown` で止まり高さが足りないと、結果が `ceiling_unknown`（`ceiling` なら `camera_too_low` のまま）。昇降機は戻す |
| `test_core_pose_unknown_at_accept` | 受け付けのとき向きが読めなければ、`LiftGoto`・`CameraPoint` を出さずに `camera_pose_unknown` |
| `test_core_restart_ends_request` | 走査の途中で再起動すると、撮り直さずに `camera_pose_unknown` で終わり、それまでの盤と見た範囲を返す。**後片付けで `CameraPoint` のヨーを戻す命令を出さない**。昇降機は戻す（今の `test_core_restart_discards` を置き換える） |
| `test_core_cleanup_limit_from_speed` | 高さの差 1.2 m・下降 0.03 m/s・余裕 10 s で `cleanup_limit_s` が 50。その時間までは待ち、過ぎたら手を離して `lift_restored: false` |
| `test_core_cleanup_limit_fallback` | 速さが `None`・0 のとき `cleanup_limit_s` は `cleanup_timeout_s` |
| `test_core_cleanup_limit_capped` | 高さの差 1.8 m・下降 0.005 m/s（370 s になる）で、`cleanup_limit_s` が `cleanup_limit_max_s`。その時間を過ぎたら手を離して `lift_restored: false` |
| `test_core_cleanup_limit_zero_when_no_restore` | `human_override` の結果の `cleanup_limit_s` は 0 |
| `test_node_result_has_cleanup_limit` | ノードの結果に `cleanup_limit_s` が入り、`cleanup_done` がその時間のうちに来る |
| `test_node_interface_version` | `status` の `interface_version` が `"2"` |

**変異チェック（実装管理担当が自分で回す）**: (1) 上限を速さに関係なく `cleanup_timeout_s` にする、(2) 再起動のあと撮り直す、(3) 向きが読めないのに `LiftGoto` を出す、(4) `ceiling_unknown` を `camera_too_low` にまとめる、のそれぞれで試験が落ちること。

## `WP-TEST-02` ホストから起こすスクリプト

**状態: 2026-11-19 マージ済み。**

**読む節**: [-tester.md](DetailedDesign-tester.md) §2・§3・§7、[-names.md](DetailedDesign-names.md) §8・§11、`scripts/demo.sh`（書き方の手本）・`tests/test_demo_script.py`。

| やること | 中身 |
| --- | --- |
| スクリプト | `scripts/ss.sh`（実行権限を付ける。`set -euo pipefail`）。[-tester.md](DetailedDesign-tester.md) §7 のとおり |
| `.gitignore` | `out/` を足す |
| 試験 | `tests/test_ss_script.py`。**偽の docker**（試験が一時フォルダに作る小さなスクリプト。受けた引数を 1 回 1 行で記録ファイルに足し、環境変数で決めた答えを返す: コンテナが動いているか・止まって残っているか・イメージが在るか・`locate_cli --status` の出力と終了コード・`exec`/`run` の終了コード）を `SS_DOCKER` で渡し、`subprocess` から呼ぶ。**本物の docker は呼ばない**ので、コンテナの中の `scripts/test.sh` で回る。待つ試験は `SS_START_WAIT_S` を小さくする |
| 揺れの直し | `tests/test_locate_cli.py` の `test_cli_busy`（[ImplementationPlan.md](../ImplementationPlan.md) §6 の 4d。偽の hve だと最初の依頼がすぐ終わり、2 つ目が「別の依頼」にならないことがある）。**試験の側で、試験が放すまで最初の依頼を `IDLE` に戻さない**（時間で長くするだけでは揺れが残る。手本は同じファイルの `SilentCleanupNode`: ノードの子クラスで偽の昇降機を差し替え、`threading.Event` が立つまで着かないようにするなど）。`locator_node.py`・`locate_cli.py` は変えない |
| 変えないもの | `ss_locator/` の中のコード・`config/locator.yaml`・`scripts/demo.sh` |

**受け入れ条件**:

```bash
docker run --rm -v "$PWD":/ws ss-system:dev bash scripts/test.sh   # 0 で終わる（今までの試験も通る）
bash -n scripts/ss.sh
docker run --rm -v "$PWD":/ws ss-system:dev bash -c \
  ". /opt/ros/humble/setup.bash && cd ss_ws && colcon build >/dev/null && . install/setup.bash && cd /ws && \
   for i in \$(seq 20); do python3 -m pytest -q ss_ws/src/ss_locator/tests/test_locate_cli.py -k busy || exit 1; done"   # 20 回とも通る
# 実装管理担当がホストで（本物の docker）:
scripts/ss.sh start --fakes        # 状態の 1 行が出て 0
scripts/ss.sh locate --yes         # 表と後片付けの完了が出て 0。out/ に png と json ができ、持ち主がホストの利用者
scripts/ss.sh stop                 # 0。コンテナが残らない
```

| 試験 | 確かめること |
| --- | --- |
| `test_start_runs_node_with_params_file` | `start` の `docker run` に `-d`・`--name ss-system`・`--network host`・`--ipc host` が付き、`/ws` にリポジトリ直下が mount され、中のコマンドに `locator_node` と `--params-file ss_ws/src/ss_locator/config/locator.yaml` がある。`--rm` は付かない |
| `test_start_overrides` | `--camera-host 192.168.5.129 --lift-host 10.0.0.2 --fakes` で `camera_host:=192.168.5.129`・`lift_host:=10.0.0.2`・`use_fakes:=true` が `--params-file` より後ろに付く。付けなければどれも付かない |
| `test_start_refuses_when_running` | コンテナが動いていると 1 で終わり、`docker run` を呼ばない |
| `test_start_removes_stale` | 止まったコンテナが残っていると、`docker rm` してから `docker run` する |
| `test_start_needs_model` | `model/lug_v3_s.pt` が無いと 1 で終わり `docker run` を呼ばない。`--fakes` なら無くても起こす（モデルの在りかは環境変数 `SS_MODEL_PATH`（既定 `<リポジトリ直下>/model/lug_v3_s.pt`）で差し替える。手本は `SS_DEMO_DEV_DIR`） |
| `test_start_waits_for_status` | 状態が 2 回目に読めると 0 で終わり、状態の 1 行が出る。上限まで読めないと 1 で終わり、`docker logs --tail 50` を呼ぶ |
| `test_start_builds_image_when_missing` | イメージが無いと `docker build` を呼ぶ。在れば呼ばない |
| `test_locate_adds_outputs` | `locate --yes` で `locate_cli` に `--yes` と `--plot out/<時刻>.png`・`--json out/<時刻>.json` が渡る。`--plot x.png` を付けるとそれだけが渡り、`out/` の分は足されない |
| `test_locate_passes_exit_code` | `locate_cli` が 4 で終わると `ss.sh locate` も 4。終わったあと `chown` を呼ぶ |
| `test_locate_not_running` | コンテナが動いていないと 1 で、`exec` を呼ばない |
| `test_stop_refuses_while_busy` | 状態が `phase=SCANNING` なら 4 で終わり `docker stop` を呼ばない。`--force` なら呼ぶ。`phase=IDLE` なら呼んで、コンテナを消す |
| `test_calib_refuses_while_running` | コンテナが動いていると 1 で、`docker run` を呼ばない。`--from <フォルダ>` だけなら動いていても起こす |
| `test_calib_adds_params_and_out` | `calib --lugs 1,0;1,1 --poses 0:20` で `mount_calib` に `--params-file ss_ws/src/ss_locator/config/locator.yaml` と `--out out/calib-<時刻>` が足され、渡した引数もそのまま渡る。`--params-file`・`--out` を付ければ足さない |
| `test_exec_sources_and_cwd` | `status`・`locate` の `docker exec` のコマンドに `/opt/ros/humble/setup.bash`・`/ws/ss_ws/install/setup.bash` と `cd /ws` がある。`start` の `docker run` に `PYTHONUNBUFFERED=1` が付く |
| `test_calib_no_build` | `calib` の `docker run` のコマンドに `colcon` が無く、`PYTHONPATH=ss_ws/src/ss_locator` と `ss_locator.mount_calib` がある |
| `test_usage` | 引数なし・知らないやることで 2 |
| `test_repo_root_from_anywhere` | 別のフォルダを作業場所にして呼んでも、`/ws` に mount されるのはリポジトリ直下 |

**変異チェック（実装管理担当が自分で回す）**: (1) `start` で `--params-file` を落とす、(2) `stop` で `phase` を見ない、(3) `calib` で動いているかを見ない、(4) `locate` で `locate_cli` の終了コードを捨てて 0 にする、(5) `calib` で `colcon build` する、(6) `test_cli_busy` で最初の依頼を放すのを試験の 2 つ目の依頼の前にする（直しが効いていれば落ちる）、のそれぞれで試験が落ちること。

## `WP-TEST-03` 撮影の記録

**状態: 2026-11-19 マージ済み。**

**読む節**: [-tester.md](DetailedDesign-tester.md) §7・§7a、`ss_locator/locator_node.py`（`_frame_events`・`_camera_parameters`・パラメータの宣言と読み込み）、`tests/test_locator_node.py`・`tests/test_ss_script.py`（書き方の手本）。

| やること | 中身 |
| --- | --- |
| ノード | `locator_node.py` に `shot_log_dir`・`shot_save_images` を足し、[-tester.md](DetailedDesign-tester.md) §7a のとおり 1 枚ごとに書く。書くのは小さな関数（例 `shot_record(...)` が 1 行の dict を作る・`append_shot(dir, record, image)` が書く）に分け、`_frame_events` からは 1 か所で呼ぶ |
| 設定 | `config/locator.yaml` に `shot_log_dir: ""`・`shot_save_images: false` を足す |
| スクリプト | `scripts/ss.sh` の `start` に `--record`・`--save-images`、`stop` の後の `chown`。使い方の文（`usage`）も直す |
| 文書 | `docs/使い方.md` §4 の表に `--record`・`--save-images` を足し、記録の場所と「静止画は実物の写真。残してよい現場でだけ」を書く |
| 変えないもの | 依頼の流れ（`locate_core.py`）・口（`ss_msgs`）・`locate_cli.py`・`mount_calib.py` |

**受け入れ条件**:

```bash
docker run --rm -v "$PWD":/ws ss-system:dev bash scripts/test.sh   # 0 で終わる（今までの試験も通る）
bash -n scripts/ss.sh
# 実装管理担当がホストで（本物の docker）:
scripts/ss.sh start --fakes --record   # 記録のフォルダ名と状態の 1 行
scripts/ss.sh locate --yes             # 0
scripts/ss.sh stop                     # 0。out/shots-<時刻>/shots.jsonl に行があり、持ち主がホストの利用者
```

| 試験 | 確かめること |
| --- | --- |
| `test_shot_log_off_by_default` | `shot_log_dir` が空なら、偽の hve で依頼を最後まで流してもファイルを 1 つも書かない |
| `test_shot_log_writes_lines` | `shot_log_dir` を一時フォルダにして偽の hve で依頼を流すと、`shots.jsonl` に撮った枚数ぶんの行ができ、各行に §7a の鍵がそろい、`lugs` が `FrameDone` に渡した金具と同じ |
| `test_shot_log_real_path_fields` | 本物の道（偽のカメラ・検出器・昇降機をノードに差し込む。手本は `test_locator_node.py` の差し替え）で、`lift_height_m`・`camera_height_m`（昇降の高さ＋`camera_height_offset_m`）・`yaw_rad`・`pitch_down_rad` が撮った静止画の値と一致する |
| `test_shot_images_only_when_asked` | `shot_save_images` が false なら jpg を書かず `photo` が `null`。true なら `shot_000000.jpg` ができ、`photo` がその名前 |
| `test_shot_log_failure_does_not_break` | 書けない場所（ファイルを置いて、そこをフォルダとして指す）でも、返す出来事が記録なしのときと同じ |
| `test_start_record` | `start --record` で `shot_log_dir:=out/shots-<時刻>` が `--params-file` より後ろに付き、`shot_save_images` は付かない。`--save-images` なら両方付く。どちらも付けなければどちらも付かない |
| `test_stop_fixes_ownership` | `stop` で `docker stop` のあとに `chown` を呼ぶ |

**変異チェック（実装管理担当が自分で回す）**: (1) `_frame_events` から記録の呼び出しを消す、(2) `shot_save_images` を見ずにいつも静止画を書く、(3) `camera_height_m` に `camera_height_offset_m` を足さない、(4) 書けないときの例外を握らない、(5) `start --record` で `shot_log_dir` を渡さない、のそれぞれで試験が落ちること。

## `WP-SCAN-01` 走査でピッチも段に振る

**状態: 2026-11-25 マージ済み（`e790ebb`）。**fk-system の依頼（盤の前で手前の吊り金具が写らず `top_not_found`）。[Spec.md](../spec/Spec.md) §1.2「撮り方」（2026-11-25 ユーザー決定）。

**読む節**: [-core.md](DetailedDesign-core.md) §3（走査の計画。**段の決まりはここが正**）、[-names.md](DetailedDesign-names.md) §5（`scan_pitch_down_deg`・`scan_view_down_max_deg`）、`ss_locator/scan_plan.py`、`ss_locator/locate_core.py`（`_begin_scanning`・`_point_current`・`_on_frame`・`_finish` の `seen_ranges`）、`ss_locator/locator_node.py`（パラメータの宣言・読み込み・`hfov_rad` を渡す所）、`tests/test_scan_plan.py`・`tests/test_locate_core.py`（書き方の手本）。

| やること | 中身 |
| --- | --- |
| 純関数 | `scan_plan.py` に `vfov_from_fy(fy, height_px=720)` と `plan_pitches(pitch_top_rad, view_down_max_rad, vfov_rad, overlap_ratio)`（段のピッチの一覧。浅い順）を足す。`vfov_rad <= 0` なら `[pitch_top_rad]` だけ。`plan_shots(yaws, pitches)` は段ごと・蛇行の順の（ヨー, ピッチ）の一覧（-core.md §3「撮る順」） |
| 依頼の流れ | `locate_core.py` で、撮る一覧を `plan_shots` の結果にする。向ける（`CameraPoint`）のはその（ヨー, ピッチ）。撮り直しは同じ（ヨー, ピッチ）。**見た方向の範囲は、全段を撮り終えたヨーだけで求める**。パラメータ `vfov_rad`（無い・0 なら 1 段で今までと同じ）と `scan_view_down_max_deg`（既定 70） |
| ノード | `locator_node.py` に `scan_view_down_max_deg`（既定 70.0）を宣言・読み込み、`vfov_rad` を `camera_K` の fy（`[1, 1]`）から求めて `hfov_rad` と同じ所で渡す |
| 設定 | `config/locator.yaml` に `scan_view_down_max_deg: 70.0` を `scan_pitch_down_deg` の次に足す（説明の 1 行コメント付き） |
| 文書 | `docs/使い方.md` に、依頼 1 回で撮る枚数が段の数ぶん増えること（実機で 3 段）と、hve のピッチが届くまでは `scan_view_down_max_deg:=58.0` で 2 段にする方法（`ss.sh` で上書きできるならその書き方。できなければその旨）を足す |
| 変えないもの | 口（`ss_msgs`）・`hve_camera*.py`・`fakes.py`・`assemble.py`・`panels.py`・`mount_calib.py`・金具を床へ戻すピッチ（静止画の応答の値のまま） |

**受け入れ条件**:

```bash
docker run --rm -v "$PWD":/ws ss-system:dev bash scripts/test.sh   # 0 で終わる（今までの試験も通る）
```

| 試験 | 確かめること |
| --- | --- |
| `test_plan_pitches_real_camera` | fy 1482.66・上 20°・下端 70°・重なり 0.1 → 3 段で 20°・約 38.2°・約 56.35°（±0.05°）。隣の段の縦の画角が重なり、一番深い段の下端がちょうど 70° |
| `test_plan_pitches_sim_camera` | fy 1082 → 2 段で 20°・約 51.6° |
| `test_plan_pitches_single` | `vfov_rad` 0 → `[上]` だけ。下端 58°・fy 1482.66 → 2 段（20°・約 44.35°）。下端が浅すぎて一番深い段が上以下 → 1 段 |
| `test_plan_shots_serpentine` | ヨー `[a, b, c]`・ピッチ `[p1, p2]` → `[(a,p1),(b,p1),(c,p1),(c,p2),(b,p2),(a,p2)]`。ピッチは単調に深くなる |
| `test_scan_points_every_tier` | 偽の hve で依頼を流すと、出た `CameraPoint`（後片付けの分を除く）が ヨーの枚数 × 段の数 で、（ヨー, ピッチ）の組が `plan_shots` の順と一致する |
| `test_scan_retry_same_tier` | 深い段で 1 枚撮れなかった（`FrameDone(ok=False)`）とき、次の `CameraPoint` が同じ（ヨー, ピッチ）で、一番浅い段に戻らない |
| `test_seen_range_needs_all_tiers` | 深い段の途中で `no_image` になったとき、返す見た方向の範囲に、深い段を撮っていないヨーの画角が入らない（全段を撮ったヨーの分だけ） |
| `test_node_passes_vfov` | ノードが `camera_K` の fy から `vfov_rad` を求めて依頼の流れに渡し、`scan_view_down_max_deg` を読む（手本は `test_locator_node.py` のパラメータの試験） |

**変異チェック（実装管理担当が自分で回す）**: (1) 段の向きに設定の `scan_pitch_down_deg` を使い続ける（全段が 20°）、(2) 蛇行をやめる／深い段から撮る、(3) 撮り直しで段の番号を 0 に戻す、(4) 見た範囲に途中の段のヨーを数える、(5) ノードで `vfov_rad` を渡さない、(6) 金具を床へ戻すピッチを設定の値にする、のそれぞれで試験が落ちること。

## `WP-TEST-04` `ss.sh start` に任意のパラメータの上書き

**状態: 2026-11-25 マージ済み（`617b572`）。**fk-system の求め（fk の sim は ss を `ss.sh start` で起こすので、`scan_view_down_max_deg` を渡せない）。ユーザー承認。

**読む節**: [-tester.md](DetailedDesign-tester.md) §7（末尾の `--param`）・§7a、`scripts/ss.sh`（`start` の引数の読み取りと `overrides`・`inner`）、`tests/test_ss_script.py`（`test_start_overrides`・`test_start_record` が手本）。

| やること | 中身 |
| --- | --- |
| スクリプト | `scripts/ss.sh` の `start` に `--param <名前>:=<値>`（と `--param=<名前>:=<値>`）を足す。-tester.md §7 のとおり: 繰り返し可・ほかの上書きの後ろに指定順・名前の形を確かめて違えば何も起こさず 1・値はコンテナの中のシェルで解釈されないよう引用（`printf %q` など）。`usage` も直す |
| 文書 | `docs/使い方.md` の `start` の表に `--param` を足す。WP-SCAN-01 で書いた「hve のピッチが届くまで 2 段にする」手順を、`locator.yaml` を書き写す方法から `--param scan_view_down_max_deg:=58.0` に改める |
| 変えないもの | ノード・設定・`locate_cli.py`・ほかのサブコマンド |

**受け入れ条件**:

```bash
docker run --rm -e ROS_DOMAIN_ID=77 -v "$PWD":/ws ss-system:dev bash scripts/test.sh   # 0 で終わる
bash -n scripts/ss.sh
# 実装管理担当がホストで（本物の docker）:
scripts/ss.sh start --fakes --param scan_view_down_max_deg:=63.0   # 状態の 1 行
docker exec ss-system bash -c '. /opt/ros/humble/setup.bash && ros2 param get /locator_node scan_view_down_max_deg'   # 63.0
scripts/ss.sh stop
```

| 試験 | 確かめること |
| --- | --- |
| `test_start_param` | `--param scan_view_down_max_deg:=63.0` で `-p scan_view_down_max_deg:=63.0` が `--params-file` より後ろ、`--camera-host` などの上書きより後ろに付く。2 つ指定すると指定順に 2 つ付く。`--param=名前:=値` の形も同じ |
| `test_start_param_bad` | `:=` が無い・名前に `-` や空白がある・値が無い（`--param` が最後）とき、1 で終わり docker を起こさない |
| `test_start_param_quoted` | 値に空白と `;` を含めても（例 `x:=a; touch /tmp/p`）、コンテナの中のシェルで 1 つの値として渡り、別のコマンドとして走らない（偽の docker が受けた `bash -c` の文字列を `bash` で語に分けて確かめる） |

**変異チェック（実装管理担当が自分で回す）**: (1) `--param` を `overrides` に足さない、(2) `--params-file` より前に付ける、(3) 値を引用しない、(4) 名前の形を確かめない、のそれぞれで試験が落ちること。

## `WP-EST-05` 金具 3〜4 個の組分けを位置だけで決める

**状態: 2026-11-26 マージ済み（`36a675c`）。**fk-system の申し送り（同じ 4 個の金具を拾っているのに、盤の面から 0.889 m だと 9 回中 3 回 `lugs_ungrouped`）。原因は輪の向きのずれが組分けの判定の境に乗ること（[-core.md](DetailedDesign-core.md) §4.2 の経緯）。ユーザー承認（2026-11-26）。spec は変えない（[Spec.md](../spec/Spec.md) §1.2「金具の取り付け角」の「輪の向きは側を決めるだけ」に実装を合わせる）。

**読む節**: [-core.md](DetailedDesign-core.md) §4.1・§4.2（**決まりは §4.2 が正**）、`ss_locator/assemble.py`、`ss_locator/panels.py`（`_make_fragments` が 3〜4 個の盤と 2 個の組をどう使うか）、`tests/test_assemble.py`・`tests/test_panels.py`。

| やること | 中身 |
| --- | --- |
| 組分け | `assemble.py` の `group` を -core.md §4.2 の決まりに書き換える。`_support`・`_rect_subset`・`_refine` など使わなくなるものは消す。`_pair_center`・`_between`・`_line_dist`・`_tol`（`panels.py` が使うもの）は残す。ファイル先頭の「変えたところ」に 1 行足す |
| 速さ | 金具が多い場面（試作の記録の場面 7、金具 43 個）で、`group` が 1 秒未満。全部の 4 個の組を作らず、近い金具（対角の上限以内）だけから作る |
| 試験の材料 | fk の sim の撮影の記録（19 回 × 15 枚、0.889 m）を `tests/fixtures/fk_sim_20261126_shots.jsonl` に置く |
| 変えないもの | 口・`lift`・`fuse`・`fit`・`panels.py`（`pos_std_m` の式も変えない）・ノード・設定 |

**受け入れ条件**:

```bash
docker run --rm -v "$PWD":/ws ss-system:dev bash scripts/test.sh   # 0 で終わる
```

| 試験 | 確かめること |
| --- | --- |
| `test_fk_sim_shots_group_four` | 材料の 19 回それぞれで、記録の検出を `lift`（`locator.yaml` のカメラの値）→ `assemble` → `panels.make_panel_tops` に通すと、盤 1 面・金具 4 個・中心が (1.488, 0.0) から 0.02 m 以内・幅と奥行きが 1.0 m と 1.2 m から 0.03 m 以内 |
| `test_group_ignores_ring_axis` | 長方形の四隅の金具で、輪の向きをでたらめ（中心を向かない）にしても 4 個の組 1 つ |
| `test_group_three_lugs` | 直角に並んだ 3 個 → 3 個の組。直角でない 3 個（cos 0.2）→ 組なし |
| `test_group_side_range` | 継ぎ目をはさむ 2 列（0.135 m）と、背中合わせの正面の列どうし（1.2 m 以上）は組まない |
| `test_group_row_of_panels` | 横に並んだ 3 面（幅 0.6・間 0.02 m）の金具 12 個 → 正しい 3 組。隣の盤とまたぐ長方形（間の列が内側にある）を取らない |
| `test_group_duplicate_lug` | 隅の金具から 0.04 m に同じ金具の重複があっても、4 個の組ができる |
| `test_group_speed` | 試作の記録の場面 7 で `group` が 1 秒未満 |
| 試作との一致 | `test_assemble_matches_proto` は、組分けを比べるのをやめ、`lift`・`fuse` の結果（金具の位置・数）が試作と一致することを比べる形に直す |

**変異チェック（実装管理担当が自分で回す）**: (1) ほかの金具が内側にある長方形を捨てない、(2) 重複の除外（0.08 m）をやめる、(3) 輪の線と中心の距離を組分けの条件に戻す、(4) 3 個を 4 個より先に取る、(5) 割り当て済みの金具を内側の判定から外す、のそれぞれで試験が落ちること。fk の記録で再生して 19 回とも 1 面になること、試作の合成データの評価（robot_v3_test）で合格が今の 76.5% を下回らないことも、実装管理担当が確かめる。

## `WP-EST-06` 金具 4 個の大きな盤を組む

**状態: 2026-12-02 マージ済み（`97e3fc8`）。**向きを問わないので「幅 1.7・奥行き 1.0」は奥行き 1.7 の盤として組める。試験では 1.7×1.7 を「組まない」にした。既存の `test_group_side_range` の 1.2 m 離れた 2 列（背中合わせの外側の列）は大きな盤として組めるので、2.5 m に直した（背中合わせは 1 つの盤として返すので、結果は同じ）。変異 (5) は緑（合成シーンでは許容の広げ方は効いていない。実物で確かめる）。fk-system からの指示（2026-12-02。fk `d253225` の Spec-open.md §1.2）。fk の現場再現版で、§4.2 の大きさを超える盤（奥行きが深い・幅が広い）が 4 個で組めず、手前の 2 個と奥行きの既定値で組まれて中心がずれた。ユーザー承認（2026-12-02）。spec は [Spec.md](../spec/Spec.md) §1.2「大きな盤」。**現場の名前・盤の名前・具体の寸法をコード・試験・コミットに書かない**（試験の寸法は丸めた値や作った値にする）。

**読む節**: [-core.md](DetailedDesign-core.md) §4.2・**§4.3（決まりは §4.3 が正）**、`ss_locator/assemble.py`（`group`）、`ss_locator/panels.py`（`make_panel_tops`。変えないが、`group` の結果がどう使われるか）、`ss_locator/locate_core.py`（`assemble.assemble` を呼ぶところ）、`ss_locator/locator_node.py`（設定の宣言と受け渡し）、`config/locator.yaml`、`tests/test_assemble.py`・`tests/test_panels.py`。

| やること | 中身 |
| --- | --- |
| 組分け | `group` に §4.3 の大きな 4 個の長方形を足す。大きさの上限は引数（`rect_width_max_m`・`rect_depth_max_m`。既定 1.5・2.5）。`assemble.assemble` も同じ引数を受けて `group` へ渡す。ファイル先頭の「変えたところ」に 1 行足す |
| 設定 | `locator.yaml` と `locator_node.py` に `rect_width_max_m: 1.5`・`rect_depth_max_m: 2.5` を足し、`locate_core` が `assemble.assemble` へ渡す（`two_lug_spacing_max_m` などと同じ通し方） |
| 速さ | 試作の記録の場面 7（金具 43 個）で `group` が 1 秒未満のまま |
| 変えないもの | 口・`lift`・`fuse`・`fit`・`panels.py`・3 個と 2 個の組の大きさ（`SIDE_MIN`・`SIDE_MAX`・`two_lug_*`・`panel_depth_*`） |

**受け入れ条件**:

```bash
docker run --rm -v "$PWD":/ws ss-system:dev bash scripts/test.sh   # 0 で終わる
```

| 試験 | 確かめること |
| --- | --- |
| `test_group_large_panel` | 幅 1.4・奥行き 2.4 の盤の四隅（`LUG_INSET` 内側）→ 4 個の組 1 つ。幅 1.5・奥行き 1.0 も 1 つ。上限を超える（幅 1.7・奥行き 1.0、幅 1.0・奥行き 2.8）は組まない |
| `test_large_panel_end_to_end` | **合成のシーン**: 機体の前方に大きな盤（奥行き 2.4・幅 1.0 と、幅 1.4・奥行き 0.9 の 2 通り）の天面の四隅の金具を置き、`locator.yaml` と同じ内部パラメータのカメラで何枚か射影して（画素に ±0.5 px 程度の乱れ、乱数の種は固定）、検出の形（根元・輪の両端）で `lift` → `assemble` → `panels.make_panel_tops` に通す。盤 1 面・金具 4 個・`depth_measured` true・中心が真値から 0.05 m 以内・幅と奥行きが 0.05 m 以内 |
| `test_group_tight_row_with_large` | 隙間なく並んだ幅 0.7 の盤 3 面（奥行き 0.86）と、その隣に隙間なく幅 1.4・奥行き 2.4 の盤 1 面。金具 16 個 → 正しい 4 組（またいだ長方形を作らない）。並びの向きを機体に対して 0°・30° の 2 通り |
| `test_group_tight_row_no_merge` | 隙間なく並んだ幅 0.7 の盤 4 面で、金具をすべて拾えば 4 組（大きな長方形を作らない）。真ん中の盤の金具 4 個だけを見落としても、両隣の盤は正しい 2 組のまま（またいだ大きな長方形は、間の列が内側にあるので作らない） |
| `test_group_back_to_back_not_large` | 背中合わせの 2 面（各奥行き 0.86）の金具 8 個 → §4.2 の 2 組のまま（外側の 4 個で大きな長方形を作らない） |
| `test_group_large_order` | 小さな盤で組める金具を、大きな長方形に先に取らせない（大きな長方形の候補が 1 つあっても、§4.2 の大きさの組と 3 個の組が先） |
| `test_rect_size_params` | `rect_depth_max_m` を 1.2 にすると奥行き 2.4 の盤は組まない（設定が効く）。`locate_core` が設定の値を `assemble` へ渡す（ノードの設定から組分けまでの通り道を縛る試験を 1 つ） |
| 既存 | `test_fk_sim_shots_group_four`・`test_group_row_of_panels`・`test_group_side_range` など今の試験はそのまま通る |

**変異チェック（実装管理担当が自分で回す）**: (1) 大きな長方形の内側の判定をやめる、(2) 大きな 4 個を §4.2 の 4 個より先に取る、(3) 大きさの上限を設定から読まず既定値に固定する（`locate_core` で渡さない）、(4) 幅と奥行きの上限を入れ替えても通らないこと（短い辺に 2.5 を許す）、(5) 大きな長方形の許容を 0.05 固定に戻すと合成のシーンの試験が落ちるか（落ちなければ許容の広げ方は要らないと記録する）。

## `WP-EST-07` 金具 3 個の大きな盤を組む

**状態: 2026-12-02 マージ済み（`89e3f06`）。**旧版と無作為の 300 場面で比べ、旧版の組はすべて残り、増えたのは残った金具の 3 個の組だけ（`group` の合計 24.7 s → 1.3 s）。隙間なく並んだ盤（見落とし 12%）で、増えた大きな 3 個のうち別の盤の金具を混ぜた組は約 2.5%（大きな 4 個と同程度。今までの大きさの組の取り違えは前からある）。fk-system からの 2 回目の指示（2026-12-02。fk `144a6d7`）。奥の金具 1 個が脇の突起に隠れて、大きな盤が 3 個しか写らない。ユーザー承認（2026-12-02）。spec は [Spec.md](../spec/Spec.md) §1.2「大きな盤」。**現場の名前・寸法をコード・試験・コミットに書かない。**

**読む節**: [-core.md](DetailedDesign-core.md) §4.2・**§4.3（#4・#6・#7 が今回）**、`ss_locator/assemble.py`（`group`・`_rect`・`fit`）、`ss_locator/panels.py`（`_rect_fragment`。変えない）、`tests/test_assemble.py`。

| やること | 中身 |
| --- | --- |
| 組分け | `group` に §4.3 #6 の大きな 3 個を足す（選ぶ順は大きな 4 個の後）。`fit`・`_rect` が大きな 3 個でも正しい中心・幅・奥行きを出すか確かめ、出なければ直す |
| 速さ | §4.3 #7。大きな長方形（4 個・3 個）の候補は、前の段で組に入った金具を含むものを作らない。内側の判定はすべての金具で当てる。**同じ入力で、今と結果（組の並び）が変わらないこと** |
| 変えないもの | 口・`lift`・`fuse`・`panels.py`・ノード・設定・§4.2 の 3 個と 4 個・2 個の組 |

**受け入れ条件**: `docker run --rm -e ROS_DOMAIN_ID=77 -v "${PWD}:/ws" ss-system:dev bash scripts/test.sh` が 0 で終わる。

| 試験 | 確かめること |
| --- | --- |
| `test_group_large_three` | 幅 1.0・奥行き 2.4 と、幅 1.4・奥行き 0.9 の盤の四隅のうち、どの 1 個を抜いても 3 個の組 1 つ。上限を超える（1.7×1.7、1.0×2.8）3 個は組まない。直角でない（cos 0.2）3 個は組まない |
| `test_large_three_end_to_end` | `WP-EST-06` の合成シーン（射影・±0.5 px）で奥の隅の 1 個を写さない（その金具を置かない）。`lift` → `assemble` → `make_panel_tops` で盤 1 面・金具 3 個・`depth_measured` true・中心と幅と奥行きが真値から 0.05 m 以内 |
| `test_large_three_hidden_by_obstacle` | 奥の金具 1 個が写らない大きな盤（奥行き 2.0・幅 1.0）の隣に、隙間なく幅 0.7・奥行き 0.86 の盤 2 面（金具はすべて写る）。正しい 3 組（大きな盤は 3 個）。並びの向き 0°・30° |
| `test_group_tight_row_large_three` | 隙間なく並んだ幅 0.7 の盤 4 面で、どの盤の金具 1 個を抜いても、大きな 3 個の長方形を作らない（抜いた盤は §4.2 の 3 個の組になる） |
| `test_group_large_three_fourth_corner` | 大きな 3 個の補った 4 つ目の隅の近く（0.1 m）に別の金具があるとき組まない |
| `test_group_large_order_three` | §4.2 の組・大きな 4 個で組める金具を、大きな 3 個に先に取らせない |
| `test_group_speed_many` | 隙間なく並んだ幅 0.7 の盤の列を 2 列以上（金具 120 個以上）で `group` が 1 秒未満。**変えた前と後で組の並びが同じ**（同じ入力で、前の段で組に入った金具を除かずに作った結果と比べる試験関数を試験の中に置いてよい） |
| 既存 | 今の試験はそのまま通る |

**変異チェック（実装管理担当）**: (1) 大きな 3 個の内側の判定をやめる、(2) 大きな 3 個を大きな 4 個・§4.2 の 3 個より先に取る、(3) `|cos|` の判定をやめる、(4) 内側の判定を組に入っていない金具だけで当てる、(5) 短い辺の上限を長い辺の上限にする。

## `WP-SCAN-02` 走査の段を実際の見下ろしで決める・依頼の途中の経過をログに出す

**状態: 2026-12-02 マージ済み（`ec8fbc2`）。**差し戻し 1 回（「着いた」などが 200 ms ごとに出続けた）。fk-system からの 2 回目の指示（2026-12-02。fk `144a6d7`）。(b) 段のピッチに取り付けのずれ（`camera_pitch_offset_deg`）を足していなかったので、一番浅い段が実際には約 33° 見下ろしになり、奥行きの深い盤の奥の列が写らない。(c) 依頼が約 150 s の `timeout` で、撮影のあとの時間に何をしていたか分からない。ユーザー承認（2026-12-02）。spec は [Spec.md](../spec/Spec.md) §1.2「撮り方」。

**読む節**: [-core.md](DetailedDesign-core.md) §3（「見下ろしの数え方」の行）・§5 の先頭（ログ）、`ss_locator/locate_core.py`（`_scan_pitches`・`_point_current`・`CameraPoint`）、`ss_locator/scan_plan.py`、`ss_locator/locator_node.py`（`_core_parameters`・カメラの外部パラメータ・依頼の流れ）、`tests/test_locate_core.py`・`test_scan_plan.py`・`test_locator_node.py`。

| やること | 中身 |
| --- | --- |
| 段の見下ろし | `plan_pitches` の結果は実際の見下ろしとし、`CameraPoint` で送る指令は `見下ろし − camera_pitch_offset_deg`。`camera_pitch_offset_deg` を `locate_core` の設定に通す。床へ戻すときのピッチ（静止画の応答の目標角 ＋ ずれ）は変えない |
| ログ | -core.md §5 の先頭のとおり。`locate_core` の出す命令・受ける出来事から、ノードで 1 行ずつ INFO に出す（受け付けからの経過秒つき）。**金具・盤の位置は出さない**。検出と組み立てにかかった時間も出す |
| `docs/使い方.md` | 依頼の途中の経過は `ss.sh logs` で見られることと、出る行の例を足す |
| 変えないもの | 口・組み立て・後片付け・設定の既定値 |

**受け入れ条件**: `docker run --rm -e ROS_DOMAIN_ID=77 -v "${PWD}:/ws" ss-system:dev bash scripts/test.sh` が 0 で終わる。

| 試験 | 確かめること |
| --- | --- |
| `test_scan_pitch_uses_offset` | `camera_pitch_offset_deg` 12.75・fy 1482.7 で、`LocateCore` が出す `CameraPoint` のピッチが 7.25°・25.4°・43.6°（±0.1°）。ずれ 0 なら 20°・38.2°・56.4° |
| `test_node_passes_pitch_offset` | ノードの設定の `camera_pitch_offset_deg` が `locate_core` に渡り、向ける命令のピッチに効く（ノード → 偽のカメラまでの通り道で縛る） |
| `test_lift_still_adds_offset` | 静止画の応答の目標角が指令（ずれを引いた値）のとき、床へ戻す外部パラメータのピッチは指令 ＋ ずれ（＝ 計画した見下ろし）になる |
| `test_far_row_visible` | 合成: カメラ 3.10 m・天面 2.35 m・ずれ 12.75°・fy 1482.7 で、一番浅い段の画面に機体から 5 m 先の天面の点が入る（今の作りでは入らない） |
| `test_progress_log` | 偽の機器で依頼 1 回を流し、ログに受け付け・段ごとの向け始め／着いた・撮る・検出・組み立て・終わり方の行が経過秒つきで出る。金具の座標の数字が出ないこと |
| `test_progress_log_not_arrived` | 向ける命令が着かない（`NOT_ARRIVED` の理由つき）・静止画が取れず撮り直す、のときに理由と撮り直しの回数が出る |

**変異チェック（実装管理担当）**: (1) 指令からずれを引かない、(2) ずれを足す向きを逆にする、(3) ノードが `camera_pitch_offset_deg` を `locate_core` へ渡さない、(4) 床へ戻すときにもずれを引いてしまう。

## `WP-EST-08` 金具から天面の縁までの寸法を設定にする

**状態: 2026-12-29 マージ済み（`a294d60`）・実機未確認。**試験 422 件・変異 3 件（小さいのでユーザーの指示で実装管理担当が直接入れた）。固定の 0.0675 m は合成データの仮の値で、実物（前面・背面 0.135・側面 0.025）と違い、返す隅が約 8 cm ずれていた。

| やること | 中身 |
| --- | --- |
| 設定 | `lug_front_inset_m`（0.135）・`lug_side_inset_m`（0.025）を足し、ノード → `locate_core` → `make_panel_tops` へ通す |
| 返す盤 | [-core.md](DetailedDesign-core.md) §4.1「金具から縁までの寸法」のとおり |
| `back_to_back_gap_max_m` | 0.30 → 0.35（実物の継ぎ目の列の間が 0.27 m で、誤差の余裕が 3 cm しか無くなるため） |
| 変えないもの | 口（`ss_msgs`）・組分けの範囲・`fit` |

| 試験 | 確かめること |
| --- | --- |
| `test_real_insets_corners` | 縁の寸法が前後 0.135・左右 0.025 の盤の四隅の金具から、天面の隅が 1 mm 以内で戻る（正面・斜め・方位を変えて） |
| `test_real_insets_pair` | 手前の 2 個だけの盤で、手前の隅が合い、奥行きが既定値になる |
| `test_real_insets_back_to_back` | 背中合わせの 8 個が 1 面になり、奥行き・幅が合う |
| `test_insets_in_core`・ノードの設定の試験 | 設定が本番の経路で返す盤に効く |

**変異チェック**: (1) 前後と左右を入れ替える、(2) `locate_core` が設定を渡さない、(3) ノードが設定を渡さない。

## `WP-LOC-09` 口の版 6（依頼で天面の高さ・縁の寸法を渡す）

**状態: 2026-12-31 マージ済み（`19ae81e`）・実機未確認。**試験 439 通過・1 スキップ・変異 6 件（下の 4 件のほか、負の値を断らない・撮影の記録が設定の高さのまま）。小さいので実装管理担当が直接入れた。読む節: [-locate.md](DetailedDesign-locate.md) §2.1・[-names.md](DetailedDesign-names.md) §9d。

| やること | 中身 |
| --- | --- |
| 型 | 依頼の最後に `top_height_m`・`lug_front_inset_m`・`lug_side_inset_m`。`INTERFACE_VERSION` を `"6"` |
| `locate_core.py` | 受け付けで検査し（`bad_dimensions`）、0 なら設定を使う。盤・金具の一覧に使う |
| `locator_node.py` | 依頼から写す。金具を床へ戻す高さと撮影の記録に、依頼の高さを使う |
| `locate_cli.py`・`locate_view.py` | 引数 3 つ。依頼の中身の行に、渡した寸法を出す |

| 試験 | 確かめること |
| --- | --- |
| `test_core_goal_dimensions` | 依頼の値が盤の幅・奥行き・高さに効き、次の依頼には残らない |
| `test_core_accept_bad_dimensions` | 負・NaN・上限超えを断り、上限ちょうどと 0 は受ける |
| `test_node_goal_dimensions` | 本番の経路（アクション）で、返す高さ・縁の寸法・**金具の位置**に効く |
| `test_cli_goal_dimensions` | 道具の引数がノードまで届く |

**変異チェック**: (1) ノードが縁の寸法を写し違える（前後と左右）、(2) 床へ戻す高さが設定のまま、(3) 道具が寸法を渡さない、(4) 次の依頼に前の値が残る。
