$ErrorActionPreference = "Stop"
$env:PYTHONUTF8 = "1"
$ProjectDirectory = Split-Path -Parent $MyInvocation.MyCommand.Path
$PythonExecutable = Join-Path $ProjectDirectory ".venv\Scripts\python.exe"

if (-not (Test-Path -LiteralPath $PythonExecutable)) {
    throw "Khong co moi truong .venv. Hay lam theo phan Cai dat trong README.md."
}

Set-Location -LiteralPath $ProjectDirectory
& $PythonExecutable "manage.py" migrate --noinput
& $PythonExecutable "start_server.py"
