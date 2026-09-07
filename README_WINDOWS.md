# Joybuy Ops Windows Local Edition

This package is designed for local use on a colleague's Windows laptop.

## What the user sees

- Download `Joybuy-Ops-Windows.zip` from GitHub Releases.
- Unzip it.
- Double-click `Joybuy Ops.exe`.
- The browser opens `http://127.0.0.1:8765/`.

## Data privacy

All imported business data is stored on the user's own computer:

```text
%LOCALAPPDATA%\JoybuyOps\data\joybuy_ops.db
```

The GitHub project does not include the owner's local database, supplier quotes,
base table, SOA data, or generated reports.

## Manual script fallback

If the executable is not available, Windows users can install Python 3 and run:

```bat
start_windows.bat
```

## Build the exe on GitHub

Push this repository to GitHub. The included workflow builds the Windows package
and publishes it as the `windows-latest` GitHub Release.
