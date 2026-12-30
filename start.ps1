$ErrorActionPreference = 'Stop'
$appDirectory = Split-Path -Parent $MyInvocation.MyCommand.Path
$python = Join-Path (Split-Path -Parent $appDirectory) '.venv/Scripts/python.exe'
if (-not (Test-Path -LiteralPath $python)) {
    throw 'Virtual environment not found. Follow README.md setup first.'
}
Push-Location $appDirectory
try {
    & $python -m streamlit run app.py --server.address 127.0.0.1 --server.port 8501
} finally {
    Pop-Location
}
