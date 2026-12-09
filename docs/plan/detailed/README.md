# docs/plan/detailed — 詳細設計書

[仕様書](../spec/README.md)（`docs/plan/spec/`）を入力とし、**実装できる形に落とした設計書。**

**本体は [DetailedDesign.md](DetailedDesign.md)。**
**2026-11-05 時点で、依頼する側との口・中の構成・作業パケットの案がある。**

---

## 1. 位置づけ

| 文書 | 役割 |
| --- | --- |
| `docs/plan/spec/` | **完成形の正本。**確定した方針はここが正 |
| **`docs/plan/detailed/`（ここ）** | **詳細設計書。**ノード名・トピック名・ピン・ファイル構成・アルゴリズム・作業パケット |
| `docs/architecture.md` | **現状実装**の保守・拡張ガイド（as-built）。実装開始時に作る |

実装に入る前に `CLAUDE.md`「方針変更時のルール」に従い、**先に `docs/plan/spec/` を更新する。**
**仕様書を詳細設計書に合わせて書き換えることはしない。**仕様書が上流である。

### 1.1 仕様書との境界

仕様書が**意図的に書かない**もの（`spec/README.md` §1.1）が、ここの担当範囲である。

| 仕様書に書くこと | 詳細設計書に書くこと |
| --- | --- |
| 「通信が途絶えたら一定時間内に止まる」 | ウォッチドッグの時間・監視する周期・実装する場所 |
| 「上限を越えて動かない」 | 検知のピン・論理・判定する関数 |

---

## 2. ファイル構成

| ファイル | 内容 | 状態 |
| --- | --- | --- |
| **[DetailedDesign.md](DetailedDesign.md)** | **本体。**設計方針・全体構成・作業パケットの一覧・目次 | 骨格 |
| [DetailedDesign-names.md](DetailedDesign-names.md) | **名前辞書。**この文書に無い名前を実装で作ってはいけない | 案 |
| [DetailedDesign-open.md](DetailedDesign-open.md) | 未確定・申し送り・レビュー指摘管理表 | 初版 |
| [DetailedDesign-locate.md](DetailedDesign-locate.md) | 盤の位置を探す口（依頼する側との ROS 2 の口） | 2026-11-05 fk-system が確かめた |
| [DetailedDesign-core.md](DetailedDesign-core.md) | 中の構成と推定（層・外部パラメータ・走査・返す盤への変換・依頼の流れ） | 2026-11-05 案 |
| [DetailedDesign-packets.md](DetailedDesign-packets.md) | 作業パケットと受け入れ条件 | 2026-11-05 案 |
| [DetailedDesign-demo.md](DetailedDesign-demo.md) | 金具認識のリアルタイム表示（本番外の道具。[Spec-demo.md](../spec/Spec-demo.md)） | 2026-11-08 案 |
| [DetailedDesign-demo2.md](DetailedDesign-demo2.md) | 展示用の金具認識の表示（demo_v2。[Spec-demo.md](../spec/Spec-demo.md) §5） | 2026-12-10 案 |
| [DetailedDesign-hve.md](DetailedDesign-hve.md) | hve-system とつなぐ部分（昇降部の使い方・止めた理由の対応。カメラモジュールは待ち） | 昇降部は実装済み（`WP-HVE-01`）。カメラモジュールは 2026-11-16 案（§7） |
| [DetailedDesign-tester.md](DetailedDesign-tester.md) | 依頼を手で試す道具（テスト用の端末のコマンド。[Spec-tester.md](../spec/Spec-tester.md)） | 2026-11-15 案 |


---

## 3. 実装者への 3 つの約束

th-system と同じ約束を置く。**詳細設計はこの 3 つを満たすように書く。**

| # | 約束 |
| --- | --- |
| **1** | **担当パケットの §2 に挙がった節だけ読めば実装できる。**仕様書を読む必要はない |
| **2** | **名前を発明する必要がない。**必要な名前はすべて [-names.md](DetailedDesign-names.md) にある |
| **3** | **完了したかどうかを自分で判定できる。**受け入れ条件はすべて実行可能なコマンドになっている |

**この 3 つが崩れている箇所を見つけたら、実装を止めて設計書側を直す。**
黙って推測で埋めない（推測は次のセッションで別の推測になる）。

---

## 4. 仕様書が更新されたとき

1. [-open.md](DetailedDesign-open.md) §2 の申し送り表を見直す（直った項目は行を消す）
2. 変更に対応する詳細設計の節と、影響する作業パケットの受け入れ条件を直す
3. **仕様書を詳細設計書に合わせて書き換えることはしない**

---

## 5. レビュー

| 回 | 時期 | 観点 | 結果 |
| --- | --- | --- | --- |
| 1 回目 | 基盤ファイル完成時 | 安全・整合 ／ 実装可能性 | 未実施 |

指摘は [-open.md](DetailedDesign-open.md) §3 に記録し、
**「対応済み」か「対応しない＋理由」に落とし切るまで完了としない。**
