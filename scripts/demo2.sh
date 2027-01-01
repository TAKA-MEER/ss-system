#!/usr/bin/env bash
set -euo pipefail

REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
VENV_DIR="${REPO_ROOT}/.venv-demo2"
MODEL_FILE="${REPO_ROOT}/model/lug_v3_s.pt"

if [[ "${1:-}" == "--setup" ]]; then
  if [[ ! -d "${VENV_DIR}" ]]; then
    python3 -m venv "${VENV_DIR}"
  fi
  PY="${VENV_DIR}/bin/python"
  "${PY}" -m pip install --upgrade pip
  "${PY}" -m pip install --index-url https://download.pytorch.org/whl/cpu torch torchvision
  "${PY}" -m pip install -r "${REPO_ROOT}/demo2/requirements.txt"
  echo "セットアップが終わりました: ${VENV_DIR}"
  exit 0
fi

PY="${VENV_DIR}/bin/python"
if [[ ! -x "${PY}" ]]; then
  echo "demo2 用の venv がありません。先に scripts/demo2.sh --setup を実行してください。" >&2
  exit 1
fi

# --model が渡されていればそちらを、無ければ既定の置き場所を確認する。
MODEL_ARG=""
prev=""
for arg in "$@"; do
  if [[ "${prev}" == "--model" ]]; then
    MODEL_ARG="${arg}"
  fi
  case "${arg}" in
    --model=*) MODEL_ARG="${arg#--model=}" ;;
  esac
  prev="${arg}"
done
if [[ -n "${MODEL_ARG}" ]]; then
  case "${MODEL_ARG}" in
    /*) CHECK_PATH="${MODEL_ARG}" ;;
    *) CHECK_PATH="${REPO_ROOT}/${MODEL_ARG}" ;;
  esac
else
  CHECK_PATH="${MODEL_FILE}"
fi
if [[ ! -f "${CHECK_PATH}" ]]; then
  echo "モデルが見つかりません: ${CHECK_PATH}" >&2
  echo "学習済みモデルをここに置いてください（配置は locator-docs の model_file を参照）。" >&2
  exit 1
fi

export PYTHONPATH="${REPO_ROOT}/ss_ws/src/ss_locator${PYTHONPATH:+:${PYTHONPATH}}"
exec "${PY}" -m ss_locator.demo2 --kiosk "$@"
