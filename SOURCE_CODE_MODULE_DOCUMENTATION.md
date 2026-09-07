# Joybuy Ops Source Code Module Documentation

Last reviewed: 2026-08-06

This document is generated from the current source code. It explains the project structure, data model, business modules, APIs, and likely extension points for future iterations.

## 1. Project Overview

This project is a local web dashboard for Joybuy operations. It supports:

- Daily base table import.
- Supplier quote import and quote management.
- Direct supply rule import.
- SOA / MSRP rule import and promotion calendar.
- Replenishment recommendation.
- Apple brand-focused replenishment and supplier market price trend review.
- Price and promotion review.
- Configurable thresholds and bilingual UI.

Runtime model:

- Backend: Python standard library HTTP server in `server.py`.
- Database: SQLite file at `data/joybuy_ops.db`.
- Frontend: static HTML / CSS / JavaScript under `static/`.
- No frontend build step is required.
- Default local address: `http://127.0.0.1:8765/`.

## 2. File Structure

```text
joybuy-ops/
  server.py
  start.command
  README.md
  SOURCE_CODE_MODULE_DOCUMENTATION.md
  data/
    joybuy_ops.db
    joybuy_ops.db-wal
    joybuy_ops.db-shm
    joybuy_ops_before_*.db
  static/
    index.html
    app.js
    styles.css
```

Main files:

- `server.py`: backend server, database schema, import logic, business calculations, API routes, CSV / Excel export.
- `static/index.html`: page structure and module containers.
- `static/app.js`: frontend state, bilingual labels, API calls, table rendering, filters, user actions.
- `static/styles.css`: page layout, tables, sticky columns, cards, calendar and responsive styles.
- `start.command`: local startup helper.
- `data/joybuy_ops.db`: active SQLite database.
- `data/joybuy_ops_before_*.db`: manual backup snapshots created during previous iterations.

## 3. Backend Architecture

`server.py` is currently monolithic. It contains all backend responsibilities:

- Constants and default settings.
- CSV / XLSX parsing helpers.
- SQLite schema creation and migrations.
- Data import handlers.
- Shared business calculation helpers.
- Replenishment logic.
- Price and promotion logic.
- Legacy country dashboard aggregation helpers.
- Retired weekly reporting helpers retained for historical data traceability.
- HTTP route handling.

Important constants:

- `DEFAULT_SETTINGS`: configurable thresholds and defaults.
- `RISK_LABELS`: risk code labels for price and replenishment.
- `REASON_LABELS`: replenishment reason labels.
- `PROMOTION_TAG_LABELS`: promotion tag labels.
- `BASE_COLUMNS`: normalized base table fields.
- `NUMERIC_BASE_COLUMNS`: base fields converted to numbers.
- `BASE_FIELD_ALIASES`: compatibility mapping for old and new base table headers.

Important entry points:

- `init_db()`: creates or migrates SQLite tables.
- `main()`: starts the local web service.
- `Handler`: HTTP request router.

## 4. Database Schema

### 4.1 `base_rows`

Stores the latest imported base table. The import is a full replacement.

Important fields:

- SKU: `item_sku_id`
- Name: `item_sku_name`
- Brand: `brandname_en`, `brandname_cn`
- Country / site: `site`
- Warehouse: `warehouse_id`, `warehouse_name`
- ERP: `purchaser_erp_acct`, `saler_erp_acct`
- Stock: `canuse_qtty`, `stock_qtty`, `intransit_qtty`
- Price: `jd_price`, `promotion_price`
- Cost: `org_inventory_unit_price`, `org_inventory_unit_price_vat`
- EAN: `upc`, `barcode`
- Sales: `sale_qtty_7days`, `sale_qtty_14days`, `sale_qtty_30days`
- GMV: `gmv_7days`, `gmv_14days`, `gmv_30days`
- Margin amount: `mdse_margin_7days`, `mdse_margin_14days`, `mdse_margin_30days`
- On-shelf / in-stock days: `onshelf_instock_days_in7days`, `onshelf_instock_days_in14days`, `onshelf_instock_days_in30days`
- Category: `item_first_cate_name`, `item_second_cate_name`, `item_third_cate_name`, `item_fourth_cate_name`

Indexes:

- `idx_base_sku`
- `idx_base_brand`
- `idx_base_first_cate`
- `idx_base_third_cate`

### 4.2 `base_stock_history`

Stores SKU-level stock snapshots from each base-table import.

Primary key:

- `(snapshot_date, site, sku)`

Important fields:

- `snapshot_date`: normalized from base table `dt_day`; falls back to import date only when missing.
- `site`, `sku`: country / site and SKU key used for comparison.
- `canuse_qtty`, `stock_qtty`, `intransit_qtty`: aggregated stock values for the same site and SKU.
- `source_file`, `imported_at`: import traceability.

Current usage:

- Pricing and Promotion compares the current base snapshot with the latest prior snapshot.
- If the same `site + sku` has higher `canuse_qtty` than the previous snapshot, the row receives the `new_arrival_yesterday` risk.

### 4.3 `supplier_quotes`

Stores supplier quotes by normalized EAN and supplier.

Primary key:

- `(normalized_ean, supplier)`

Important behavior:

- Same normalized EAN + supplier is overwritten.
- Missing rows from a shorter new file are retained.
- A full clear and a supplier-level clear are both supported.

Fields:

- `normalized_ean`

### 4.4 `inventory_aging_rows`

Stores the latest imported true inventory aging base. This table is intentionally
separate from `base_rows` because it comes from a different source than the daily
operational base table.

Primary key:

- `(site, sku)`

Important behavior:

- Import is a full replacement.
- XLSX imports scan all worksheets and choose the best inventory-aging sheet.
- The preferred sheet is one whose name contains `库存底表` and whose headers include
  `SKU_ID` / `SKU` plus `Aged_Amt_*` aging amount buckets.
- For the supplied replenishment workbook pattern, the importer automatically chooses
  `98 库存底表` instead of `_DATA`.

Important fields:

- `site`, `sku`, `original_ean`, `normalized_ean`
- `sku_name`, `brand`, `third_category`
- `purchaser_erp_acct`, `saler_erp_acct`
- `canuse_qtty`, `stock_qtty`, `inventory_amount_vat`
- `aged_amount_buckets`: JSON object such as `{"60-90": 123.45, "365+": 67.89}`
- `aged_qty_buckets`: JSON object with matching quantity buckets.
- `source_sheet`, `source_file`, `updated_at`

Current usage:

- Pricing and Promotion uses this table to flag aged-inventory risk by `site + sku`.
- EAN is stored for reference, but SKU and country are the primary matching keys.
- `original_ean`
- `sku_name`
- `net_price`
- `supplier`
- `updated_at`
- `source_file`

### 4.5 `supplier_quote_history`

Stores every supplier quote observation at import time.

Purpose:

- Preserve daily supplier market price changes.
- Support Apple market price trend analysis.
- Keep current quote logic unchanged while adding a historical layer.

Fields:

- `normalized_ean`
- `original_ean`
- `sku_name`
- `net_price`
- `supplier`
- `observed_at`
- `source_file`

Behavior:

- Every valid supplier quote import row is appended to history.
- The current quote table is still overwritten by normalized EAN + supplier.
- Existing current quotes are backfilled once as initial history when the new table is empty.

### 4.6 `apple_product_master`

Stores generic brand-focused product master data. The table name remains `apple_product_master` for compatibility with the existing database and legacy API names.

Primary key:

- `sku`

Fields:

- `sku`
- `brand`
- `model`
- `marketing_flag`
- `npi`
- `part_number`
- `normalized_ean`
- `original_ean`
- `description`
- `updated_at`
- `source_file`

Import behavior:

- Import replaces only brands included in the imported file.
- If the imported file has no `Brand` / `品牌` column, rows default to `Apple` for backward compatibility with older Apple templates.
- Expected source fields include:
  - `SKU-更新版`
  - `model`
  - `Marketing Flag`
  - `NPI`
  - `Part Number`
  - `UPC/EAN`
  - `Description`

Purpose:

- Keep Apple special dimensions outside the daily base table.
- Enrich Apple replenishment with model, launch / promo flag, NPI status, Part Number, and Apple description.
- Provide a stable brand-specific layer for large promotion planning and manual FCST review.
- Support product-series drilldown and capacity sorting in the Apple brand focus page.

### 4.7 `direct_rules`

Stores brand-level direct supply rules.

Primary key:

- `brand_key`

Import behavior:

- Import replaces the whole direct rule table.

Fields:

- `brand`
- `is_direct`
- `designated_supplier`
- `has_soa`

### 4.8 `soa_rules`

Stores SOA and MSRP rules.

Important behavior:

- Import supports SKU-based and EAN-based matching.
- For brands included in the uploaded file, old SOA rows for those brands are deleted first.
- Other brands' SOA rows are retained.

Fields:

- `sku`
- `normalized_ean`
- `original_ean`
- `brand`
- `start_date`
- `end_date`
- `soa_amount`
- `msrp`
- `source_file`

Indexes:

- `idx_soa_brand`
- `idx_soa_ean`
- `idx_soa_sku`

### 4.9 `settings`

Stores configurable parameters as JSON values by key.

Defaults are defined in `DEFAULT_SETTINGS`, but database values override defaults.

Current default settings:

```text
forecast_days = 28
forecast_weight_7 = 0.50
forecast_weight_8_14 = 0.30
forecast_weight_15_30 = 0.20
forecast_floor_ratio = 0.50
forecast_cap_ratio = 3.00
min_effective_days = 3
min_effective_sales = 1
nondirect_margin_floor = -0.10
apple_quote_margin_min = 0.02
price_competitiveness_turnover_days = 90
promotion_tag_margin_min = 0.15
promotion_tag_inventory_min = 10000
promotion_tag_turnover_min = 20
hero_inventory_top_percent = 0.10
hero_fcst_sales_top_percent = 0.10
vat_rate = 0.19
soa_expiry_alert_days = 7
price_rounding = 0.99
```

### 4.10 Retired Reporting Tables

Weekly reporting was retired from the active system on 2026-08-06. These tables are retained in
`data/joybuy_ops.db` for historical traceability only:

- `reporting_periods`
- `reporting_skus`
- `reporting_inbound`
- `reporting_snapshots`
- `reporting_adjustments`
- `reporting_inbound_allocations`

Historical purpose:

- Maintain SKU reporting scope.
- Store baseline and weekly snapshots.
- Import inbound purchase data.
- Generate report inventory and sales.
- Record manual adjustments.
- Export brand-level report packages.

## 5. Import Layer

### 5.1 Tabular Parsing

Functions:

- `decode_text()`
- `parse_csv_bytes()`
- `parse_xlsx_bytes()`
- `read_tabular()`
- `dict_rows()`

Supported formats:

- CSV.
- XLSX.

Notes:

- XLSX parsing is implemented directly from the zipped XML structure.
- Old binary `.xls` is not explicitly supported.
- CSV decoding attempts common encodings.

### 5.2 Base Import

Functions:

- `base_header_lookup()`
- `base_value()`
- `base_site_context()`
- `infer_site()`
- `normalize_base_record()`
- `import_base()`

Behavior:

- Base import replaces all existing `base_rows`.
- Headers are normalized through `BASE_FIELD_ALIASES` to support old and new base table formats.
- Numeric fields are normalized through `num()`.
- Country / site is inferred when explicit site data is missing.
- Current logic supports using `team_id` prefix as a country signal, including `CB1`.
- If site cannot be resolved, the value falls back to `UNKNOWN`.

Future note:

- New base table format changes should usually be handled by extending `BASE_FIELD_ALIASES` and `normalize_base_record()` instead of changing business modules directly.

### 5.3 Supplier Quote Import

Function:

- `import_quotes()`

Behavior:

- Reads the first four columns only.
- Column titles may vary, but order is expected to be:
  1. EAN
  2. SKU name
  3. net purchase price
  4. supplier
- Same normalized EAN + supplier overwrites existing quote.
- Different suppliers for the same EAN can coexist.
- Shorter quote files do not delete old rows.
- Supplier-level deletion is handled through `DELETE /api/quotes?supplier=...`.
- Every valid imported quote is also appended to `supplier_quote_history` for daily market price trend analysis.

### 5.4 Brand Master Import

Function:

- `import_apple_master()`

Behavior:

- Imports generic brand master data.
- Uses `Brand` / `品牌` to decide which existing brand rows to replace.
- If Brand is missing, defaults to `Apple`.
- Uses `SKU-更新版` / `SKU` as the required SKU key.
- Reads brand focus dimensions:
  - Brand.
  - Model.
  - Marketing Flag / sub-series.
  - NPI.
  - Part Number.
  - UPC / EAN.
  - Description.
- Stores normalized EAN for quote and base matching.
- The import page links to `/api/template?kind=brand_master`, which downloads the current brand master table so the user can review the last import before editing and reimporting.

The module intentionally keeps this table separate from `base_rows` because brand master data is a planning dimension, not a daily operational base table.

### 5.5 Direct Rule Import

Function:

- `import_direct_rules()`

Behavior:

- Import replaces all existing direct rules.
- Used as the single source of truth for brand direct supply status.

Fields:

- Brand.
- Direct or not.
- Designated supplier.
- Has SOA or not.

### 5.6 SOA Import

Function:

- `import_soa()`

Behavior:

- Supports SKU or EAN matching.
- SKU and EAN modes do not require both fields at the same time.
- Imported brands replace previous SOA rows for those same brands.
- Other brands are retained.

Important fields:

- SKU or EAN.
- Brand.
- Start date.
- End date.
- SOA amount, net of VAT.
- MSRP.

### 5.7 Retired Reporting Imports

The frontend no longer exposes reporting imports. Backend import routes for reporting now return
`Brand Reporting has been retired`.

Legacy functions retained in `server.py`:

- `import_reporting_baseline()`
- `import_reporting_inbound()`

Historical behavior:

- Baseline import initializes reporting SKUs and prior differences.
- Inbound import stores weekly received quantities.
- If an inbound SKU is not already in reporting scope, it is automatically added and starts from zero previous report inventory.

## 6. Shared Data Normalization

### 6.1 EAN Normalization

Functions:

- `normalize_ean()`
- `extract_eans()`

Rules:

- Empty values are ignored.
- Numeric EANs are normalized by removing leading zeros.
- `001` and `1` are treated as the same EAN.
- Multiple EANs in a field can be split by comma, semicolon, pipe, slash, or whitespace.
- Base rows may contain multiple EANs through `upc` and `barcode`; all extracted EANs participate in matching.

### 6.2 Supplier Normalization

Function:

- `normalize_supplier_name()`

Behavior:

- Trims supplier text.
- Converts supplier names to a normalized uppercase key for matching and display consistency.

### 6.3 Canonical Base Rows

Function:

- `canonical_base_rows()`

Purpose:

- Produces one usable row per site + SKU for calculation modules.

Behavior:

- Replenishment and price modules require country + ERP query context.
- If multiple rows exist for the same SKU and site:
  - Prefer rows where `warehouse_id == site`.
  - Otherwise use a representative row.
  - Stock, usable stock, and in-transit quantities are summed.

## 7. Forecast Logic

Function:

- `forecast()`

Inputs:

- 7-day sales.
- 14-day sales.
- 30-day sales.
- On-shelf / in-stock effective days.
- Configured forecast weights and forecast horizon.

Default logic:

```text
rate_7 = sale_qtty_7days / effective_days_7
rate_8_14 = (sale_qtty_14days - sale_qtty_7days) / effective_days_8_14
rate_15_30 = (sale_qtty_30days - sale_qtty_14days) / effective_days_15_30

weighted_daily_rate =
  rate_7 * forecast_weight_7
  + rate_8_14 * forecast_weight_8_14
  + rate_15_30 * forecast_weight_15_30

baseline_30d_rate = sale_qtty_30days / effective_days_30

bounded_daily_rate =
  clamp(weighted_daily_rate,
        baseline_30d_rate * forecast_floor_ratio,
        baseline_30d_rate * forecast_cap_ratio)

fcst_units = ceil(bounded_daily_rate * forecast_days)
```

Safeguards:

- If sales or effective days are insufficient, forecast can be null or zero.
- `min_effective_days` and `min_effective_sales` are configurable.

## 8. Gross Margin Logic

Function:

- `gross_margin()`

Formula:

```text
sell_net = sell_gross / (1 + vat_rate)
effective_cost_net = max(0, cost_net - active_soa_amount_net)
gross_margin_rate = (sell_net - effective_cost_net) / sell_net
```

SOA behavior:

- SOA amount is net of VAT.
- SOA only applies when current date or selected calendar period falls within the SOA date range.
- Active SOA is selected by SKU or EAN match.
- If multiple active SOA rows match, the highest available SOA amount is used.

## 9. HERO SKU Logic

Function:

- `hero_sku_map()`

Purpose:

- Identifies key SKUs for filtering in replenishment and price modules.

Two configurable standards:

1. Inventory + in-transit amount ranking:

```text
inventory_amount = (canuse_qtty + intransit_qtty) * inventory_unit_cost
```

2. FCST sales amount ranking:

```text
fcst_sales_amount = fcst_units * current_price
```

Configuration:

- `hero_inventory_top_percent`
- `hero_fcst_sales_top_percent`

## 10. Replenishment Module

Main functions:

- `replenishment_rows()`
- `matched_quotes()`
- `supplier_rankings()`
- `supplier_margin_threshold()`
- `filter_rows()`
- `csv_export()`

### 10.1 Replenishment Quantity

Formula:

```text
suggested_qty = max(0, ceil(fcst_units - canuse_qtty - intransit_qtty))
```

Important behavior:

- Suggested replenishment quantity itself does not check supplier quote margin.
- Products without replenishment demand can still be included for query when "show all" is enabled.

### 10.2 Suggested Amount Sorting

Current replenishment sorting uses suggested amount, not quantity.

Formula:

```text
suggested_unit_cost =
  recommended_supplier_net_price
  OR first_reference_quote_net_price
  OR base_inventory_unit_cost

suggested_amount = suggested_qty * suggested_unit_cost
```

Rows are sorted by `suggested_amount` descending.

### 10.3 Supplier Ranking

Supplier quotes are matched by normalized EAN.

Ranking behavior:

- Lowest qualifying supplier becomes Top 1.
- Top 2 and Top 3 are kept as reference quotes.
- If the cheapest quotes do not satisfy required margin, they can appear in reference columns while Top 1 shows sourcing needed.

Margin thresholds:

- Apple: use `apple_quote_margin_min`.
- Non-Apple direct supply: no margin validation.
- Non-Apple non-direct supply: use `nondirect_margin_floor`.

Direct designated supplier behavior:

- If the direct rule has a designated supplier, supplier recommendation is restricted to that supplier.
- If the designated supplier quote does not qualify, the row is flagged.

### 10.4 Replenishment Risks

Common risk codes include:

- `missing_sales`
- `price_equals_jd`
- `no_quote`
- `designated_quote_unqualified`
- `quote_margin_unqualified`

### 10.5 Replenishment Export

Export is generated by `csv_export()` with module type `replenishment`.

Current export includes:

- Basic SKU information.
- Stock and in-transit.
- FCST.
- Suggested quantity.
- Suggested unit cost.
- Suggested amount.
- Recommended supplier.
- Top reference quotes.
- Risk information.

## 11. Price and Promotion Module

Main functions:

- `promotion_rows()`
- `weighted_history_price()`
- `round_price()`
- `promotion_calendar_payload()`
- `promotion_calendar_export()`
- `filter_rows()`
- `csv_export()`

### 11.1 Default Visibility

Default list excludes rows that are:

- No stock.
- No in-transit.
- Not listed.

Exception:

- Search, calendar filters, and specific tag/risk filters can force matching rows to appear.

### 11.2 Current Price

Current price prefers promotion price:

```text
current_price = promotion_price OR jd_price
```

Risk:

- If promotion price equals JD price, the row is flagged because the SKU may not actually be under promotion.

### 11.3 Recommended Price

The recommendation combines historical price, direct supply logic, MSRP, and margin requirement.

General logic:

- Use recent GMV and sales to derive weighted historical price.
- Calculate cost and margin using real direct / SOA status.
- Current promotion price deviation from recommended price is not flagged; that legacy
  risk has been retired.

Direct supply:

- If direct supply has active SOA and MSRP, MSRP is preferred.
- If no active SOA, the module recommends a price that satisfies margin requirement where applicable.
- Direct products mainly focus on MSRP compliance.

Rounding:

- Controlled by `price_rounding`.
- Default behavior targets prices ending in `.99`.

### 11.4 Price Risks

Common risk codes include:

- `stocked_offshelf`: has stock or in-transit but not listed.
- `empty_listed`: no stock and no in-transit but still listed.
- `missing_price`
- `price_equals_jd`
- `price_competitiveness_doubt`
- `aged_inventory`: true inventory aging data has value in aging buckets at or above the configured threshold.
- `new_arrival_yesterday`: same site and SKU has higher available stock than the previous base snapshot.
- `direct_msrp_mismatch`
- SOA expiry or invalid date risks.

Retired price risks:

- `price_deviation`: no longer calculated.
- `missing_cost`: no longer calculated.
- `jd_margin_conflict`: no longer calculated.

### 11.5 Price Competitiveness Risk

Risk condition:

```text
available_stock > 0
AND available_stock / fcst_daily > price_competitiveness_turnover_days
```

This configurable threshold is stored in settings. In-transit quantity is intentionally excluded
from this risk, because items with no available stock should not be flagged for current-price
competitiveness solely because future inbound exists.

### 11.6 Aged Inventory Risk

The true inventory aging base is imported through the independent `inventory_aging`
import type. Pricing and Promotion matches it by:

```text
site + sku
```

Risk condition:

```text
SUM(aged amount buckets whose bucket lower bound >= aged_inventory_days_min) > 0
```

Examples:

- If `aged_inventory_days_min = 60`, the module includes `60-90`, `90-120`,
  `120-150`, `150-180`, `180-240`, `240-300`, `300-365`, and `365+`.
- The importer ignores aggregate helper columns such as `可用库存90天以上库龄金额`
  when detailed buckets exist, to avoid double counting.

The table and CSV export expose:

- Aged inventory threshold days.
- Aged inventory value.
- Aged inventory quantity.

### 11.7 Promotion Tag

Promotion tag is applied when all configured conditions are met:

```text
gross_margin_rate > promotion_tag_margin_min
inventory_cost > promotion_tag_inventory_min
AND (
  fcst_turnover_days is empty
  OR fcst_turnover_days > promotion_tag_turnover_min
)
```

Price and promotion export supports basic SKU information, third category from `item_third_cate_name`, and cost / margin information.

### 11.8 Calendar Filter Behavior

Promotion calendar groups SOA events by:

- Brand.
- Start date.
- End date.
- MSRP availability.

When a calendar event is selected:

- The price table filters to related SKU rows.
- SKU-level MSRP is shown for that selected SOA period, not only the current active SOA.
- SOA net amount and SOA-adjusted gross cost are included where available.

Calendar claim behavior:

- Claimed events can be hidden.
- UI supports showing all calendar events and changing claim status.

## 12. Brand Focus Module

Main functions:

- `import_apple_master()`
- `apple_master_lookup()`
- `apple_focus_rows()`
- `quote_history_for_eans()`
- `quote_trend_for_row()`
- `filter_apple_focus_rows()`
- `annotate_apple_focus_metrics()`
- `apple_export_groups()`
- `apple_focus_xlsx()`

### 12.1 Module Placement

The brand focus module is implemented as a separate `Brand Focus` page rather than a filter inside standard replenishment.

Reason:

- Standard replenishment answers "what should be replenished and from whom."
- Brand-specific review also needs brand, model, Marketing Flag / sub-series, NPI, Part Number, launch / campaign context, and supplier market price movement.
- Keeping it separate avoids overloading the general replenishment table while still reusing the same replenishment calculation.

### 12.2 Data Sources

The Brand Focus view combines:

- Daily base table.
- Current supplier quotes.
- Supplier quote history.
- Base-table warehouse quote fields: `org_inventory_unit_price` and `org_inventory_unit_price_vat`.
- Direct supply rules.
- SOA rules.
- Brand product master.
- Existing replenishment forecast and supplier selection logic.

### 12.3 Matching Logic

Rows enter the Brand Focus view only when the base row SKU exists in the latest imported `apple_product_master` table.

Important behavior:

- The brand master table is the SKU whitelist for this special module.
- Brand name is not used as a fallback.
- EAN is not used as a fallback.
- EAN remains useful after SKU admission for supplier quote matching and market price trend lookup.

Reason:

- The special module should reflect the user's imported Apple planning list exactly.
- This avoids unintended inclusion when a base-table SKU shares an EAN with a brand master row but is not present in the imported SKU list.

### 12.4 Apple Dimensions

The page exposes these Apple-specific dimensions:

- Product series, based on `model`.
- Model.
- Marketing Flag.
- NPI.
- Part Number.
- Apple description.
- EAN.
- Parsed capacity / storage, such as `256GB`, `512GB`, or `1TB`.
- Recommended supplier.
- Need replenishment flag.

These dimensions help isolate cases where large promotion plans or new product launch effects make the normal FCST and current selling price less reliable.

### 12.4.1 Product Series Drilldown

The Apple page renders rows as a product-series hierarchy.

Current behavior:

- First-level rows are product series, for example `iPhone`, `Mac`, `Watch`, `Accessories`, and `TV & Home`.
- Users can click a series row to expand or collapse SKU detail.
- `iPhone` is expanded by default.
- Series summary rows aggregate SKU count, available quantity, in-transit quantity, suggested replenishment quantity, and suggested replenishment value.
- Detail rows below each series are sorted by Apple variant / Marketing Flag, then parsed capacity, then product name.

Capacity parsing:

- The parser first looks for values followed by `SSD` or `storage`.
- If no explicit storage marker exists, it uses general capacity patterns such as `128GB`, `256GB`, `512GB`, `1TB`, or `2TB`.
- TB values are converted to GB for sorting, so `1TB` sorts after `512GB`.

### 12.5 Market Price Trend

Supplier market trend uses `supplier_quote_history`.

For each Apple SKU:

- Collect all normalized EANs.
- Find quote history by supplier.
- Use the latest observed quote as the current market quote.
- Compare with the prior observation from the same supplier when available.
- Show:
  - Latest market price.
  - Previous market price.
  - Absolute price change.
  - Percentage price change.
  - Supplier-level reference quotes.

Current limitation:

- Historical trend begins from the date quote history was introduced.
- Existing current supplier quotes are backfilled once as an initial observation, but older daily changes before this release cannot be reconstructed.

### 12.6 Apple Filters

Frontend filters:

- Country.
- ERP.
- Search by SKU, model, Part Number, EAN, or name.
- Model.
- Marketing Flag.
- NPI.
- Recommended supplier.
- Needs replenishment only.

### 12.7 Apple Metrics

Top metrics:

- Apple SKU count.
- Suggested replenishment value.
- Available turnover days: summed available stock divided by summed FCST daily for the current filtered result.
- Turnover days including in-transit: summed available plus in-transit stock divided by summed FCST daily for the current filtered result.

Table-level metrics:

- Each SKU detail row displays available turnover days, turnover days including in-transit, and FCST Mix.
- Each product-series summary row aggregates available stock, in-transit stock, FCST daily, FCST units, suggested replenishment quantity, and suggested replenishment value before calculating turnover and FCST Mix.
- FCST Mix denominator is total FCST units after all Brand Focus filters have been applied.

### 12.8 Apple Export

The Apple brand focus page supports exporting the current filtered result to Excel.

Endpoint:

- `/api/apple-focus/export`

Export behavior:

- Uses the same country, ERP, search, model, Marketing Flag, NPI, supplier, and needed-only filters currently applied on the page.
- Exports an `.xlsx` file, not CSV.
- Includes product-series summary rows and SKU detail rows.
- Applies different fill colors by product series so series are visually separated in Excel.
- Summary rows are bold.
- Detail rows under the same series share that series color.

Important export fields:

- Product series.
- SKU.
- SKU name.
- Model.
- Marketing Flag / variant.
- NPI.
- Part Number.
- EAN.
- Capacity.
- FCST.
- Current price.
- Warehouse quote, shown as net and gross values.
- Available and in-transit stock.
- Available turnover days.
- Turnover days including in-transit.
- FCST Mix.
- Suggested replenishment quantity and value.
- Recommended supplier and quote prices.
- Supplier margin.
- Latest market price, previous market price, market change, and change rate.
- Risk.

## 13. Retired Overview Modules

The former Overview and Country Overview pages were removed from active navigation and page structure on 2026-07-17.

Current behavior:

- The default page is now Data Management (`imports`).
- The sidebar no longer exposes Overview or Country Overview.
- The frontend no longer initializes Country Overview from navigation or language changes.
- Legacy backend helpers such as `overview_payload()` and the `/api/country-overview` route are temporarily retained for historical compatibility, but they are not exposed in the UI.

## 14. Retired Weekly Reporting Module

Status as of 2026-08-06:

- Removed from sidebar navigation and page structure.
- Reporting baseline and weekly inbound import cards are no longer exposed.
- Reporting API routes now return `Brand Reporting has been retired`.
- Historical database tables and helper functions remain in the source for traceability only.

Retired helper functions:

- `import_reporting_baseline()`
- `import_reporting_inbound()`
- `ensure_inbound_reporting_skus()`
- `generate_reporting_week()`
- `reporting_payload()`
- `adjust_reporting_row()`
- `reporting_brand_package()`
- `reporting_xlsx()`

### 14.1 Historical Reporting Goal

The reporting module tries to generate brand-facing weekly reported sales and inventory while:

- Not changing imported inbound quantities.
- Avoiding negative sales.
- Keeping week-to-week inventory math coherent.
- Gradually converging reported inventory toward actual inventory.
- Keeping reported sales within inbound and opening inventory constraints.

### 14.2 Baseline Logic

Baseline import records:

- SKU.
- EAN.
- Last reported inventory.
- Last actual inventory.
- Last reported weekly sales.
- Last actual weekly sales.

Baseline differences are preserved and then gradually reduced in future weeks.

### 14.3 Inbound Logic

Inbound import records weekly received quantity.

If inbound SKU does not exist in reporting scope:

- It is automatically added.
- Previous reported inventory starts from zero.

Current logic considers recent inbound allocation:

- If actual next-week inventory equals prior actual inventory minus actual sales, no inbound is assumed for that SKU.
- If not equal, the difference is treated as inbound-driven and checked against recent actual inbound purchase orders.
- Recent inbound is used as an invariant to adjust reported inventory closer to actual inventory while changing sales within constraints.

### 14.4 Weekly Generation

Generation uses:

- Previous reporting snapshot.
- Current base table 7-day sales.
- Current base inventory.
- Imported inbound.
- Recent inbound allocation.
- Configured convergence speed.

Constraints:

```text
report_sales_week >= 0
report_sales_week <= opening_report_inventory + recognized_inbound_week
report_inventory = opening_report_inventory + recognized_inbound_week - report_sales_week
```

### 14.5 Manual Adjustments

Function:

- `adjust_reporting_row()`

Behavior:

- User can override report sales.
- System recalculates report inventory from the inventory equation.
- Adjustment is recorded in `reporting_adjustments`.

### 14.6 Brand Package Export

Function:

- `reporting_brand_package()`

Behavior:

- Exports a ZIP package.
- Each brand receives a separate Excel file.
- Output language is English.
- Each file includes historical weekly columns instead of deleting old weeks.

Core output fields:

- EAN.
- SKU.
- SKU name.
- Report inventory by week.
- Report sales by week.

## 15. API Routes

### 15.1 GET Routes

Handled in `Handler.do_GET()`.

Important endpoints:

- `/api/status`
- `/api/settings`
- `/api/promotion-calendar`
- `/api/promotion-calendar/export`
- `/api/query-options`
- `/api/replenishment`
- `/api/apple-focus`
- `/api/apple-focus/export`
- `/api/promotions`
- `/api/template`
- `/api/export`

Retired endpoints:

- `/api/reporting`
- `/api/reporting/brand-package`

Brand master download:

- `/api/template?kind=brand_master`
- `/api/template?kind=apple_master` remains supported as a legacy alias.
- Returns the last imported brand master data as CSV.
- Headers match the import format:
  - `Brand`
  - `SKU-更新版`
  - `model`
  - `Marketing Flag`
  - `NPI`
  - `Part Number`
  - `UPC/EAN`
  - `Description`

### 15.2 POST Routes

Handled in `Handler.do_POST()`.

Important endpoints:

- `/api/import/base`
- `/api/import/quotes`
- `/api/import/brand_master`
- `/api/import/apple_master` remains supported as a legacy alias.
- `/api/import/direct`
- `/api/import/soa`

Retired endpoints:

- `/api/import/reporting_baseline`
- `/api/import/reporting_inbound`
- `/api/reporting/generate`
- `/api/reporting/adjust`

### 15.3 PUT Routes

Handled in `Handler.do_POST()` with method check.

Endpoint:

- `/api/settings`

### 15.4 DELETE Routes

Handled in `Handler.do_DELETE()`.

Endpoint:

- `/api/quotes`

Behavior:

- Without supplier parameter: clears all supplier quotes.
- With `supplier`: clears quotes for that supplier only.

## 16. Frontend Architecture

### 16.1 HTML

File:

- `static/index.html`

Responsibilities:

- Defines navigation.
- Defines import cards.
- Defines replenishment table section.
- Defines Apple brand focus section.
- Defines price and promotion section.
- Defines settings section.

### 16.2 JavaScript

File:

- `static/app.js`

Major areas:

- Global state: `state`.
- Bilingual dictionary: `i18n`.
- Settings metadata: `settingDefs`.
- API helper: `api()`.
- Navigation: `setView()`.
- Status and import summary: `loadStatus()`, `renderStatus()`, `renderQuoteSummary()`.
- Legacy country overview functions remain in the file but are not connected to active navigation.
- Query gate: `queryString()`, `loadQueryOptions()`, `runScopedQuery()`.
- Apple brand focus: `appleQueryString()`, `renderAppleState()`, `loadAppleFocus()`, `trendReferences()`.
- Apple hierarchy rendering: `appleSeriesGroups()`, `renderAppleGroupedRows()`, `appleDetailRow()`.
- Promotion calendar: `loadPromotionCalendar()`, `renderPromoCalendarFilter()`, `exportSelectedPromoSoa()`.
- Replenishment table: `loadReplenishment()`.
- Price table: `loadPromotions()`.
- Reporting UI render helpers and event bindings were removed from the active frontend.
- Imports: `upload()`.
- Quote clearing: `clearQuotes()`, `clearSupplierQuotes()`.
- Settings: `loadSettings()`, `renderSettings()`, `saveSettings()`.

### 16.3 CSS

File:

- `static/styles.css`

Responsibilities:

- General layout.
- Cards and forms.
- Tables.
- Sticky columns.
- Scrollable regions.
- Calendar layout.
- Retired reporting table styles retained for historical compatibility.

## 17. User Workflow

Typical daily / weekly workflow:

1. Maintain direct rules and SOA rules as needed.
2. Import latest base table.
3. Optionally import supplier quote files.
4. Import or refresh brand master data when brand-specific product dimensions change.
5. Review supplier quote coverage and last update time.
6. Use replenishment module:
   - Select country.
   - Enter ERP.
   - Review demand, suggested amount, supplier recommendation, and risks.
   - Export selected results if needed.
7. Use Apple brand focus when Apple needs special review:
   - Select country.
   - Enter ERP.
   - Filter by model, Marketing Flag, NPI, Part Number, supplier, or search.
   - Review normal replenishment result alongside Apple dimensions and market price trend.
8. Use price and promotion module:
   - Select country.
   - Enter ERP.
   - Review risks, promotion calendar, MSRP, SOA, cost, margin, and promotion tags.
   - Export results if needed.

## 18. Important Extension Points

### 18.1 Adding New Base Fields

Recommended files / functions:

- `BASE_COLUMNS`
- `NUMERIC_BASE_COLUMNS`
- `BASE_FIELD_ALIASES`
- `normalize_base_record()`
- `init_db()`
- frontend render functions if the field must be displayed.

Use alias mapping first when source headers change.

### 18.2 Adding New Risk Types

Recommended files / functions:

- `RISK_LABELS`
- Replenishment or promotion row builder.
- `localize_rows()`
- frontend filter and render logic if needed.

### 18.3 Changing Forecast Logic

Recommended functions:

- `forecast()`
- `DEFAULT_SETTINGS`
- settings UI definition in `static/app.js`.

### 18.4 Changing Supplier Recommendation Logic

Recommended functions:

- `supplier_margin_threshold()`
- `matched_quotes()`
- `supplier_rankings()`
- `replenishment_rows()`

### 18.5 Changing Price Recommendation Logic

Recommended functions:

- `weighted_history_price()`
- `gross_margin()`
- `promotion_rows()`
- `round_price()`

### 18.6 Retired Reporting Logic

Reporting is no longer an active module. Do not add new reporting features unless the module is
explicitly reactivated. Historical functions:

- `ensure_inbound_reporting_skus()`
- `allocate_recent_inbound()`
- `generate_reporting_week()`
- `adjust_reporting_row()`
- `reporting_brand_package()`

### 18.7 Adding More Brand Focus Modules

Recommended approach:

- Keep each special brand master table separate from `base_rows`.
- Reuse `replenishment_rows()` for core demand and supplier logic.
- Add a brand-specific enrichment layer similar to `apple_focus_rows()`.
- Add quote trend support through `supplier_quote_history` when market price changes matter.
- Build the frontend as a dedicated page if the brand-specific dimensions change decision logic materially.

## 19. Known Technical Constraints

Current constraints to keep in mind:

- `server.py` is large and monolithic. Future larger changes would benefit from splitting it into modules.
- There is no authentication. This is suitable for local use, not public hosting.
- There is no automated test suite in the repository.
- CSV / XLSX parsing is custom; very unusual Excel structures may fail.
- `.xls` is not explicitly supported.
- Imports run synchronously in the HTTP request.
- Date comparison works best with ISO-style dates.
- Settings are permissive JSON values; invalid values can create unexpected behavior if not validated carefully.
- SQLite WAL files are present; stop the service before copying the live database if a consistent manual backup is required.
- Apple quote trends only become meaningful after multiple supplier quote imports have been captured in `supplier_quote_history`.

## 20. Suggested Future Refactor Plan

If the system continues to grow, a practical refactor sequence would be:

1. Split `server.py` into:
   - `db.py`
   - `imports.py`
   - `forecast.py`
   - `replenishment.py`
   - `brand_focus.py`
   - `pricing.py`
   - `country.py`
   - `reporting.py`
   - `api.py`
2. Add a small automated test suite for:
   - EAN normalization.
   - Forecast.
   - Gross margin with SOA.
   - Supplier ranking.
   - Reporting weekly inventory equation.
3. Add schema versioning for future database migrations.
4. Add import validation previews before writing data.
5. Add backup / restore operations in the UI.
6. Move large table rendering to reusable frontend helpers.

## 21. Operational Notes

Start service:

```bash
cd /Users/torreswang/Documents/Codex/2026-06-09/files-mentioned-by-the-user-base/outputs/joybuy-ops
python3 server.py --no-browser
```

Open dashboard:

```text
http://127.0.0.1:8765/
```

If the service is interrupted:

- Start it again with the command above.
- Refresh the browser.
- Existing imported data remains in `data/joybuy_ops.db`.

When making code changes:

- Back up `data/joybuy_ops.db` before risky reporting or import logic changes.
- Verify Python syntax with `python3 -m py_compile server.py`.
- Verify frontend syntax with `node --check static/app.js` if Node is available.
- Refresh `http://127.0.0.1:8765/` to test UI behavior.
