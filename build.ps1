$ErrorActionPreference = "Stop"

if (-not (Get-Command uv -ErrorAction SilentlyContinue)) {
    throw "UV is required. Install it from https://docs.astral.sh/uv/"
}

uv sync
uv run ruff format .
uv run ruff check .
uv run pytest
uv run pyinstaller --clean --noconfirm PathMigrator.spec

New-Item -ItemType Directory -Force dist/templates, dist/resources, dist/config, dist/logs | Out-Null
if (-not (Test-Path -LiteralPath "dist/config/config.json")) {
    Copy-Item config/config.json dist/config/config.json
}
Get-ChildItem -Path templates -File | ForEach-Object {
    $destination = Join-Path "dist/templates" $_.Name
    if (-not (Test-Path -LiteralPath $destination)) {
        Copy-Item -LiteralPath $_.FullName -Destination $destination
    }
}
Copy-Item -Force resources/* dist/resources/

Write-Host "Built dist/PathMigrator.exe"
