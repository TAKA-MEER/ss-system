# 展示用 demo_v2 の PowerShell 起動スクリプト (DetailedDesign-demo2.md §6.3)。
param(
    [switch]$Setup,
    [Parameter(ValueFromRemainingArguments = $true)][string[]]$Rest
)

$RepoRoot = Split-Path -Parent $PSScriptRoot
$VenvDir = Join-Path $RepoRoot ".venv-demo2"
$VenvPython = Join-Path $VenvDir "Scripts\python.exe"
$ModelFile = Join-Path $RepoRoot "model\lug_v3_s.pt"
$Requirements = Join-Path $RepoRoot "demo2\requirements.txt"

if ($Setup) {
    if (-not (Test-Path $VenvPython)) {
        py -m venv $VenvDir
        if (-not (Test-Path $VenvPython)) {
            python -m venv $VenvDir
        }
    }
    & $VenvPython -m pip install --upgrade pip
    & $VenvPython -m pip install --index-url https://download.pytorch.org/whl/cpu torch torchvision
    & $VenvPython -m pip install -r $Requirements
    Write-Host "セットアップが終わりました: $VenvDir"
    exit 0
}

if (-not (Test-Path $VenvPython)) {
    Write-Error "demo2 用の venv がありません。先に scripts/demo2.ps1 -Setup を実行してください。"
    exit 1
}

$ModelArg = $null
for ($i = 0; $i -lt $Rest.Count; $i++) {
    if ($Rest[$i] -eq "--model" -and $i + 1 -lt $Rest.Count) {
        $ModelArg = $Rest[$i + 1]
    } elseif ($Rest[$i] -like "--model=*") {
        $ModelArg = $Rest[$i].Substring(8)
    }
}
if ($ModelArg) {
    if ([System.IO.Path]::IsPathRooted($ModelArg)) {
        $CheckPath = $ModelArg
    } elseif (Test-Path $ModelArg) {
        $CheckPath = (Resolve-Path $ModelArg).Path
    } else {
        $CheckPath = Join-Path $RepoRoot $ModelArg
    }
} else {
    $CheckPath = $ModelFile
}
if (-not (Test-Path $CheckPath)) {
    Write-Error "モデルが見つかりません: $CheckPath"
    Write-Error "学習済みモデルをここに置いてください (locator.yaml の model_file を参照)。"
    exit 1
}

$env:PYTHONPATH = Join-Path $RepoRoot "ss_ws\src\ss_locator"
& $VenvPython -m ss_locator.demo2 --kiosk @Rest
exit $LASTEXITCODE
