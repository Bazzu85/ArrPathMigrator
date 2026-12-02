# PathMigrator

PathMigrator is a Windows desktop application for previewing and migrating
filesystem paths stored in SQLite databases. It supports Sonarr, Radarr, and
custom SQLite databases.

## Features

- Open, inspect, search, and browse SQLite databases
- Configure independent table/column targets and path mappings
- Create, edit, duplicate, import, export, and load JSON templates
- Preview affected records without changing data
- Create timestamped backups before migration
- Run migrations transactionally in a background thread
- Cancel operations and view live, color-coded logs
- Switch between Italian and English

## Requirements

- Windows 10/11
- Python 3.12+ for development
- UV for development and builds

UV is not required by the standalone executable.

## Development

```powershell
uv sync
uv run python main.py
# or
uv run path-migrator
```

Run tests and quality checks:

```powershell
uv run pytest
uv run ruff check .
uv run ruff format .
```

## Build

PowerShell:

```powershell
.\build.ps1
```

Command Prompt:

```bat
build.bat
```

Direct build:

```powershell
uv run pyinstaller --clean --noconfirm PathMigrator.spec
```

The standalone executable and distribution resources are written to `dist\`.

## Distribution layout

```text
dist\
  PathMigrator.exe
  config\
    config.json
  templates\
  resources\
  logs\
```

The build scripts populate these folders. Missing writable folders are also
created automatically at startup.

Existing files in `dist\config\` and `dist\templates\` are preserved when
building. Default configuration and templates are copied only when missing.

## Backup and restore

Before each migration, PathMigrator creates:

```text
database.db.backup_YYYYMMDD_HHMMSS
```

To restore, close the application and replace the original database with the
backup copy.

## Configuration

`config/config.json`:

```json
{
  "language": "it",
  "log_level": "INFO",
  "theme": "dark"
}
```

## Template format

```json
{
  "name": "Sonarr Docker Migration",
  "targets": [
    {"table": "Series", "column": "Path"},
    {"table": "EpisodeFiles", "column": "RelativePath"}
  ],
  "path_mappings": [
    {"old_path": "H:\\Series", "new_path": "/media/tv"},
    {"old_path": "D:\\Anime", "new_path": "/media/anime"}
  ]
}
```

Sonarr and Radarr examples are included and remain fully editable.