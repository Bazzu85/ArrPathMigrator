# PathMigrator

PathMigrator is a Windows desktop application for finding and migrating
filesystem paths stored in SQLite databases. It is designed for databases used
by [Sonarr](https://sonarr.tv/), [Radarr](https://radarr.video/), and other
applications that store paths in SQLite.

Use it when media or other files move to a new disk, server, or Docker mount.
PathMigrator works directly on a database you select; it does not connect to
Sonarr, Radarr, or any remote service.

## Contents

- [Features](#features)
- [Requirements](#requirements)
- [Run the application](#run-the-application)
- [Build for Windows](#build-for-windows)
- [Using PathMigrator](#using-pathmigrator)
- [Templates](#templates)
- [Configuration and logs](#configuration-and-logs)
- [Backups and recovery](#backups-and-recovery)
- [Development](#development)
- [Project structure](#project-structure)

## Features

- Open and browse SQLite databases, tables, columns, and records.
- Search records within the selected table.
- Search for a path across every column in the database and see which
  table/column contains matches and how many records match.
- Add a selected table/column to migration targets using the button or
  double-click; search results can also be added using either method.
- Define multiple table/column targets and old-to-new path mappings.
- Preview the number of affected records before migrating.
- Create, edit, rename, duplicate, import, export, and delete JSON templates.
- Back up the database before migration and run updates in a transaction.
- Request cancellation while a migration is running; uncommitted changes are
  rolled back.
- View live operation logs and save application logs to disk.
- Use the interface in English or Italian.

## Requirements

### Running the packaged application

- Windows 10 or Windows 11.
- No Python or UV installation is needed for the packaged executable.

The Windows executable is generated at `dist\PathMigrator.exe` by the build
steps below.

### Running from source or building

- Windows 10 or Windows 11.
- Python 3.12 or later.
- [UV](https://docs.astral.sh/uv/).

## Run the application

To run from source:

```powershell
uv sync
uv run python main.py
```

Alternatively, run the installed command:

```powershell
uv run path-migrator
```

To run a packaged build, launch `dist\PathMigrator.exe`.

## Build for Windows

From PowerShell:

```powershell
.\build.ps1
```

From Command Prompt:

```bat
build.bat
```

Both scripts synchronize dependencies, format and lint the code, run the test
suite, build the executable with PyInstaller, and populate `dist\` with
distribution resources.

The build preserves existing files in `dist\config\` and `dist\templates\`.
Default configuration and templates are copied only when their destination
files do not already exist. This lets you rebuild without losing local settings
or edited templates.

To run PyInstaller directly:

```powershell
uv run pyinstaller --clean --noconfirm PathMigrator.spec
```

The direct PyInstaller command builds the executable; use one of the build
scripts to also populate the distribution folders.

## Using PathMigrator

1. **Open a database.** Choose the SQLite database file to inspect or migrate.
   The original database is not changed by browsing or analysis.
2. **Find the relevant paths.** Select a table to browse its records, or enter
   a path in the database browser's search field to search across all tables
   and columns. Results show the table, column, and matching record count.
3. **Choose migration targets.** Select a column in the database browser and
   click **Add selected column to migration** or double-click it. You can also
   add, edit, duplicate, or remove targets in the migration panel.
4. **Define path mappings.** Add each old path and its replacement, for
   example `H:\Series` → `/media/tv`.
5. **Preview.** Click **Analyze** to view the number of matching records for
   each target and mapping. Analysis does not update the database.
6. **Migrate.** Click **Start migration**, review the confirmation summary,
   and confirm. PathMigrator creates a backup, applies the updates in a
   transaction, and reports progress in the live log.

Path searches and migration previews count rows containing the old path as a
substring. Migrations replace occurrences of that substring, not just values
that exactly equal the old path. Review the preview and confirmation summary
carefully before proceeding. When a replacement starts with `/`, backslashes
in the resulting value are normalized to forward slashes.

## Templates

Templates store a name, a list of table/column targets, and a list of path
mappings. Example:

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

Bundled starter templates for Sonarr and Radarr are available in the
application. They include common target columns; add mappings that match your
own old and new paths. Templates are editable JSON files and can be imported
or exported from the application.

## Configuration and logs

For a packaged executable, writable application files live next to
`PathMigrator.exe`. When running from source, they live in the project
directory.

```text
config\
  config.json
templates\
logs\
  application.log
```

The default configuration is:

```json
{
  "language": "it",
  "log_level": "INFO",
  "theme": "dark"
}
```

Supported languages are `it` and `en`. The log level can be `DEBUG`, `INFO`,
`WARNING`, `ERROR`, or `CRITICAL`. The current theme is `dark`. These options
can also be changed in the application's settings.

## Backups and recovery

Before each migration, PathMigrator creates a timestamped copy beside the
database being migrated. For example:

```text
database.db.backup_YYYYMMDD_HHMMSS
```

To restore a backup, close PathMigrator and any other application using the
database, then copy the desired backup over the database file. Keep your own
backup of important databases as well.

## Development

Install dependencies and run the application:

```powershell
uv sync
uv run python main.py
```

Run tests and lint:

```powershell
uv run pytest
uv run ruff check .
```

Format the code:

```powershell
uv run ruff format .
```

## Project structure

```text
database\       SQLite access and migration queries
models\         Application data models
services\       Configuration, localization, logging, migration, and templates
ui\             PySide6 windows and panels
resources\      Translations and application icon
templates\      Bundled Sonarr and Radarr starter templates
tests\          Automated tests
```
