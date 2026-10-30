# Reelio build script — produces dist\Reelio\Reelio.exe
# Run from the project root:  powershell -ExecutionPolicy Bypass -File .\build.ps1

$ErrorActionPreference = "Stop"
Set-Location $PSScriptRoot

$venvPython = Join-Path $PSScriptRoot "venv\Scripts\python.exe"
if (-not (Test-Path $venvPython)) {
    Write-Error "Virtualenv not found: $venvPython"
}

# Activate the venv for this session. We also invoke the venv's python
# directly below, so the script still works under a strict execution policy.
$activate = Join-Path $PSScriptRoot "venv\Scripts\Activate.ps1"
if (Test-Path $activate) {
    & $activate
}

# Install pyinstaller if not present in the venv. (No stderr redirects
# here: under ErrorActionPreference=Stop, PowerShell 5.1 turns redirected
# native stderr into a terminating error.)
$hasPyInstaller = & $venvPython -c "import importlib.util as u; print('yes' if u.find_spec('PyInstaller') else 'no')"
if ($hasPyInstaller -ne "yes") {
    Write-Host "== Installing pyinstaller =="
    & $venvPython -m pip install pyinstaller
    if ($LASTEXITCODE -ne 0) {
        Write-Error "pip install pyinstaller failed"
    }
}

Write-Host "== Building Reelio.exe (PyInstaller) =="
& $venvPython -m PyInstaller Reelio.spec --clean --noconfirm
if ($LASTEXITCODE -ne 0) {
    Write-Error "PyInstaller build failed"
}

$exe = Join-Path $PSScriptRoot "dist\Reelio\Reelio.exe"
if (-not (Test-Path $exe)) {
    Write-Error "Expected build output missing: $exe"
}

Write-Host ""
Write-Host "Build OK: $exe"
