param([string]$OutputDirectory = 'dist/singlefile')

$ErrorActionPreference = 'Stop'
Push-Location (Split-Path $PSScriptRoot -Parent)
try {
    uv sync --extra build --extra dev
    if ($LASTEXITCODE -ne 0) { throw 'Dependency installation failed' }
    uv run --no-sync python scripts/check_docs.py
    if ($LASTEXITCODE -ne 0) { throw 'Profile or embedded asset verification failed' }
    $releaseDirectory = (New-Item -ItemType Directory -Force -Path $OutputDirectory).FullName
    uv run --no-sync python -m PyInstaller --noconfirm --distpath $releaseDirectory factoryprep.spec
    if ($LASTEXITCODE -ne 0) { throw 'Executable build failed' }
    $releaseExecutable = Join-Path $releaseDirectory 'factoryprep.exe'
    uv run --no-sync python scripts/smoke_exe.py $releaseExecutable
    if ($LASTEXITCODE -ne 0) { throw 'Standalone executable smoke check failed' }
    Write-Host "Built $releaseExecutable"
} finally {
    Pop-Location
}
