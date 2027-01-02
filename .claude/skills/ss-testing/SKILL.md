---
name: ss-testing
description: ss-system の試験とビルドの回し方（Docker の scripts/test.sh・展示デモ demo_v2 のホストでの試験）と、Windows・Git Bash・WSL・worktree での癖、変異チェックの戻し方、スクリプトの文字コードと実行権限。試験を回す、ビルドする、受け入れ検査をする、.sh／.ps1 を足す前に読む。
---

# 試験とビルド

## コマンド

リポジトリ直下から。本体は Docker（Ubuntu 22.04）で回す。

```bash
docker build -t ss-system:dev -f docker/Dockerfile .
docker run --rm -v "$PWD":/ws ss-system:dev bash scripts/test.sh
```

- **Git Bash から打つときは `MSYS_NO_PATHCONV=1` を付け、`$PWD` ではなく `$(pwd -W)` を渡す**（パスが変換されて壊れる）。PowerShell なら `${PWD}` のままでよい。
- pytest は実行ファイルが無い場合があるため `python3 -m pytest` を使う。Ubuntu 22.04 の apt 版 pip 22 は `--break-system-packages` に対応しない。

展示デモ（demo_v2）の試験はホストでも回せる（venv は `scripts/demo2.ps1 -Setup` で作り、pytest は別に入れる）:

```bash
PYTHONPATH=ss_ws/src/ss_locator .venv-demo2/Scripts/python.exe -m pytest ss_ws/src/ss_locator/tests/test_demo2_core.py ss_ws/src/ss_locator/tests/test_demo2_server.py
```

## 変異チェック

- **`Copy-Item`・`cp -p` で戻すと mtime が古いままになり、colcon／setuptools が `install/` へのコピーを省いて、変異が入ったままのコードで試験してしまう**（2026-11-05、WP-EST-01）。git が clean でも install が古いことがある。
  戻したあと mtime を今にする（`(Get-Item <file>).LastWriteTime = Get-Date`／`touch <file>`）か、`ss_ws/build/ss_locator`・`ss_ws/install/ss_locator` を消してから回す。

## ビルドが古いとき

- Windows から bind mount した `ss_ws` では colcon が clock skew の警告を出し、型定義を戻した後も古い生成物を使うことがある。`ss_ws/build/ss_msgs` と `ss_ws/install/ss_msgs` を消して再ビルドする。

## worktree

- orca で作った worktree には gitignore 済みのもの（`model/`・`.venv-demo2/`・`.briefs/`）が無い。worktree 内で用意するか、本体側の環境で worktree を指して回す。`.briefs/tmp/` も作る。

## スクリプトを足すとき

- **Windows PowerShell 5.1 で動かす `.ps1` に日本語を書くなら UTF-8 の BOM 付きで保存する**（無いと cp932 として読み、`Unexpected token` になる）。
- **Windows で足した `.sh` は git に実行権限なし（100644）で入る**（Ubuntu で「許可がありません」）。`git update-index --chmod=+x <file>` で直してコミットする。
