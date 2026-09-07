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

Runtime logs are stored here:

```text
%LOCALAPPDATA%\JoybuyOps\logs\joybuy_ops.log
```

The GitHub project does not include the owner's local database, supplier quotes,
base table, SOA data, or generated reports.

If Chrome shows `ERR_EMPTY_RESPONSE`, close any old `Joybuy Ops.exe` process in
Task Manager, download the latest release again, and check the log file above.

## Manual script fallback

If the executable is not available, Windows users can install Python 3 and run:

```bat
start_windows.bat
```

## Build the exe on GitHub

Push this repository to GitHub. The included workflow builds the Windows package
and publishes it as the `windows-latest` GitHub Release.
