# joybuy-ops-windows-local

Joybuy Operations Console for Windows local use.

This is a local desktop-style package for replenishment, supplier sourcing, and pricing / promotion review. Each colleague runs the app on their own Windows laptop, and imported business data stays on that laptop.

## How To Use

1. Open the GitHub repository.
2. Go to **Releases**.
3. Download `Joybuy-Ops-Windows.zip` from the latest Windows release.
4. Unzip the file.
5. Double-click `Joybuy Ops.exe`.
6. The browser opens:

```text
http://127.0.0.1:8765/
```

## Where Data Is Stored

The GitHub repository does not contain business data.

After a user imports files, local data is stored on that user's own Windows computer:

```text
%LOCALAPPDATA%\JoybuyOps\data\joybuy_ops.db
```

This includes base tables, supplier quotes, SOA / MSRP data, direct-supply rules, brand master data, and inventory-aging data.

Runtime logs are stored here:

```text
%LOCALAPPDATA%\JoybuyOps\logs\joybuy_ops.log
```

## Included Modules

- Data import and maintenance
- Supplier quote management
- Replenishment recommendations
- Brand Focus
- Pricing & Promotion
- Configurable business parameters

## Important Notes

- The `.exe` is not committed directly into the source-code file list.
- GitHub Actions builds the Windows `.exe` automatically after each push to `main`.
- The ready-to-use Windows package is published under **Releases** as `Joybuy-Ops-Windows.zip`.
- If a colleague only downloads the source code, they will not see the packaged `.exe`.
- If Chrome shows `ERR_EMPTY_RESPONSE`, close any old `Joybuy Ops.exe` process in Task Manager, download the latest release again, and check the log file above.
- If a base import succeeds but the country dropdown is empty, refresh the page or download the latest release; current builds refresh country options automatically after base import.

## Manual Fallback

If the executable package is unavailable, install Python 3 on Windows and run:

```bat
start_windows.bat
```
