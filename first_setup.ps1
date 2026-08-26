$ErrorActionPreference = "Stop"
$env:PYTHONUTF8 = "1"
$ProjectDirectory = Split-Path -Parent $MyInvocation.MyCommand.Path
$PythonExecutable = Join-Path $ProjectDirectory ".venv\Scripts\python.exe"

if (-not (Test-Path -LiteralPath $PythonExecutable)) {
    throw "Khong co moi truong .venv. Hay cai dependencies theo README.md truoc."
}

Set-Location -LiteralPath $ProjectDirectory
& $PythonExecutable "manage.py" migrate --noinput
& $PythonExecutable "manage.py" setup_family
