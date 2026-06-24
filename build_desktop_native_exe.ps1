$ErrorActionPreference = "Stop"
$projectRoot = Split-Path -Parent $MyInvocation.MyCommand.Path
Set-Location $projectRoot

if (Get-Command py -ErrorAction SilentlyContinue) {
  py -3 -m PyInstaller `
    --noconfirm `
    --clean `
    --name OptimalSamplesDesktop `
    --onedir `
    --windowed `
    desktop_app.py
  exit $LASTEXITCODE
}

if (Get-Command python -ErrorAction SilentlyContinue) {
  python -m PyInstaller `
    --noconfirm `
    --clean `
    --name OptimalSamplesDesktop `
    --onedir `
    --windowed `
    desktop_app.py
  exit $LASTEXITCODE
}

throw "Python 3 was not found in PATH. Install Python and try again."
