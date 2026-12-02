@echo off
setlocal
where uv >nul 2>nul
if errorlevel 1 (
  echo UV is required. Install it from https://docs.astral.sh/uv/
  exit /b 1
)
uv sync
uv run ruff format .
uv run ruff check .
uv run pytest
uv run pyinstaller --clean --noconfirm PathMigrator.spec
if errorlevel 1 exit /b 1
mkdir dist\templates 2>nul
mkdir dist\resources 2>nul
mkdir dist\config 2>nul
mkdir dist\logs 2>nul
if not exist "dist\config\config.json" copy /Y config\config.json dist\config\config.json >nul
for %%F in (templates\*.json) do if not exist "dist\templates\%%~nxF" copy /Y "%%F" "dist\templates\%%~nxF" >nul
xcopy /E /I /Y resources dist\resources >nul
echo Built dist\PathMigrator.exe
