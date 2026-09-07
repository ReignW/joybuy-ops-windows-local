# Joybuy Operations Console Windows Local Edition User Guide

## 1. What This App Does

Joybuy Operations Console is a local Windows app with a browser-based interface for:

- Maintaining the base table, supplier quotes, brand master data, direct-supply rules, and SOA / MSRP data.
- Calculating replenishment recommendations, recommended suppliers, and sourcing risks.
- Reviewing pricing and promotion risks, including listing status mismatch, price issues, new arrivals, and aged inventory.
- Exporting filtered CSV or Excel results.

This is not a cloud system. Each colleague runs `Joybuy Ops.exe` on their own Windows laptop. The app starts a local service and opens:

```text
http://127.0.0.1:8765/
```

## 2. Download And Start

1. Open the GitHub repository.
2. Go to **Releases**.
3. Download the latest `Joybuy-Ops-Windows.zip`.
4. Unzip the file.
5. Double-click `Joybuy Ops.exe`.
6. The browser opens automatically.

If the browser does not open, visit:

```text
http://127.0.0.1:8765/
```

Do not use the source-code file list as the Windows package. The `.exe` is built by GitHub Actions and published under **Releases**.

## 3. Where Data Is Stored

All business data stays on the user's own Windows laptop:

```text
%LOCALAPPDATA%\JoybuyOps\data\joybuy_ops.db
```

Runtime logs are stored here:

```text
%LOCALAPPDATA%\JoybuyOps\logs\joybuy_ops.log
```

The GitHub repository does not include real base data, supplier quotes, inventory, SOA data, brand master data, or exports.

## 4. Data Management

Open **Data Management** first.

### 4.1 Base Table

Purpose: the main source for replenishment, pricing, and Brand Focus calculations.

The app includes the base data source link:

```text
https://joybuy-easybi.jd.com/preview/5810?system=bi-new&sheet-id=kQLbxr-Ic9
```

Workflow:

1. Click **Open Base Data Source**.
2. Download the latest base table from EasyBI.
3. Return to the app and import the file.

Import behavior:

- Each import fully replaces the previous base table.
- Country dropdowns refresh automatically after a successful base import.
- The app reads country from `site`; if `site` is missing, it tries to infer country from the `team_id` prefix.

The app also includes a **Base Template** for compatible field names.

### 4.2 Supplier Quotes

Purpose: match supplier quotes by EAN and recommend sourcing options.

Template fields:

```text
EAN, SKU Name, Net Purchase Price, Supplier
```

Import behavior:

- The app reads the first four columns.
- Header names may vary, but column order must stay the same.
- The same `EAN + Supplier` overwrites the prior quote.
- Quotes missing from a shorter new file are retained.
- Use clear-all or supplier-level delete when quotes should be removed.

### 4.3 Brand Master Data

Purpose: enrich Brand Focus with brand, model, series, NPI, and Part Number dimensions.

Template fields:

```text
Brand, SKU-更新版, model, Marketing Flag, NPI, Part Number, UPC/EAN, Description
```

Import behavior:

- SKU is the primary key.
- If the file includes `Brand`, only brands included in the file are replaced.
- Legacy Apple files without `Brand` default to `Apple`.
- The page includes both **Download Current Brand Master** and **Download Brand Master Template**.

### 4.4 Direct-Supply Rules

Purpose: define whether each brand is direct-supply, has a designated supplier, and has SOA.

Template fields:

```text
品牌, 是否直供, 指定供应商, 是否有SOA
```

Import behavior:

- Import fully replaces all prior direct-supply rules.
- The page includes both **Download Current Rules** and **Download Direct Rules Template**.

### 4.5 SOA & MSRP

Purpose: maintain tax-exclusive SOA amounts and MSRP during campaign periods.

Template fields:

```text
SKU, EAN, 品牌, SOA开始时间, SOA结束时间, SOA金额, MSRP
```

Import behavior:

- Either SKU or EAN is enough.
- For brands included in the uploaded file, all prior SOA rows are deleted and replaced by the new import.
- Brands not included in the uploaded file are not changed.
- SOA amount is stored as tax-exclusive value.

## 5. Replenishment

Before calculation, select:

- Country
- ERP

Then click **Calculate**.

Core formula:

```text
Suggested replenishment quantity = FCST - in-transit quantity - available inventory
```

FCST uses weighted valid daily sales from the last 7 days, days 8-14, and days 15-30, with a 30-day baseline cap/floor to reduce extreme spikes.

Supplier recommendation:

- SKU matching uses EAN.
- `001` and `1` are treated as the same EAN.
- UPC and Barcode from the base table both participate in quote matching.
- Apple uses Apple Quote Margin as the supplier-quote margin floor.
- Non-Apple direct-supply SKUs do not check supplier quote margin.
- Non-Apple non-direct SKUs use Non-Direct Margin Floor.
- Top 1 supplier must meet the margin requirement; otherwise the row shows sourcing required and lists unqualified quotes as references.

## 6. Brand Focus

Brand Focus is used to review special brands or product series with brand master dimensions.

Common filters:

- Country
- ERP
- Brand
- Model
- Marketing Flag
- NPI
- Recommended supplier
- Needs replenishment only

Displayed metrics include:

- FCST
- Current price
- Inventory
- Suggested replenishment
- Available turnover
- Turnover including in-transit
- FCST Mix
- Warehouse quote
- Recommended supplier
- Market price trend

## 7. Pricing & Promotion

Before calculation, select country and ERP.

The default list hides rows that do not need action. Searching by SKU or EAN can still show hidden rows.

Main risks include:

- Promotion price equals JD price.
- Inventory or in-transit units while not listed.
- No inventory or in-transit units while still listed.
- Inventory increased vs previous base import.
- Current price competitiveness is questionable.
- Direct-supply price does not match MSRP.
- SOA expires soon or invalid SOA date.
- Aged inventory.

Aged inventory uses the True Inventory / Aging Base. The threshold is configurable in Settings. For example, if the threshold is `60`, the app sums `60-90` and later aging buckets; if the amount is greater than zero, the row is flagged.

## 8. Settings

Settings include:

- FCST coverage days
- 7-day, 8-14-day, and 15-30-day weights
- FCST cap and floor ratios
- Non-direct replenishment margin floor
- Apple quote margin floor
- Price competitiveness turnover limit
- Aged inventory risk days
- Promotion tag conditions
- HERO SKU ranking thresholds
- VAT rate
- SOA expiry alert days
- Recommended price ending rule

Saved settings apply to the next calculation and export.

## 9. Troubleshooting

### Base import succeeded but country dropdown is empty

Refresh the page. Current builds refresh country dropdowns automatically after base import.

You can also open:

```text
http://127.0.0.1:8765/api/query-options
```

Expected output:

```json
{"sites":["DE","FR","NL","UK"]}
```

### Chrome shows ERR_EMPTY_RESPONSE

1. End any old `Joybuy Ops.exe` process in Task Manager.
2. Download the latest Release.
3. Unzip and double-click `Joybuy Ops.exe` again.
4. If it still fails, check:

```text
%LOCALAPPDATA%\JoybuyOps\logs\joybuy_ops.log
```

### A SKU or EAN cannot be found

Check whether it exists in the imported base table, supplier quotes, or brand master data. The app does not fetch missing SKU/EAN data from external systems automatically.

### Is data shared across colleagues?

No. Each colleague's imports stay on their own laptop. Your imported supplier quotes do not automatically sync to another user's laptop.
