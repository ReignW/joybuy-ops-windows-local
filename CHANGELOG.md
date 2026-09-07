# Changelog

## 2026-09-07

- Added built-in EasyBI base data source link to the Data Management page.
- Added built-in downloadable templates for Base, Supplier Quotes, Brand Master Data, Direct-Supply Rules, and SOA & MSRP.
- Reworked GitHub documentation into a concise root README plus detailed Chinese and English user guides.
- Updated the Windows release workflow so the packaged zip includes both user guides.

## 2026-09-02

- Added an independent True Inventory / Aging Base import entry in Data Management.
- Added automatic worksheet detection for inventory-aging imports; workbooks with `_DATA` and `98 库存底表` now select the real inventory sheet.
- Added `inventory_aging_rows` to store SKU/site aging amount and quantity buckets separately from daily `base_rows`.
- Added configurable `aged_inventory_days_min` and the Pricing & Promotion `aged_inventory` risk.
- Added aged inventory value to the Pricing & Promotion table and export.
- Imported the latest provided aging workbook into the new aging table for validation.

## 2026-08-28

- Changed the Pricing & Promotion price-competitiveness risk to use available-stock turnover only; in-transit quantity no longer triggers this risk.
- Retired three Pricing & Promotion risk checks: promotion price deviation from recommendation, missing purchase cost, and margin target conflict with JD price.
- Removed the retired risks from backend calculation, risk filters, and active Settings configuration.
- Updated source documentation to mark the retired risk codes as inactive.

## 2026-08-06

- Added Brand Focus available turnover, turnover including in-transit, and FCST Mix metrics.
- Updated Brand Focus table aggregation and Excel export so turnover and FCST Mix follow the current filters.
- Retired the Brand Reporting module from the active dashboard.
- Removed Brand Reporting navigation, page section, import cards, adjustment dialog, and frontend event bindings.
- Disabled reporting templates, imports, generation, adjustment, and brand package export APIs with an explicit retired response.
- Removed the reporting convergence setting from the active Settings page.
- Hid retired reporting import records from the current Data Management import log.
- Kept historical reporting database tables and helper functions in place for traceability; no stored reporting data was deleted.
- Updated `README.md` and `SOURCE_CODE_MODULE_DOCUMENTATION.md` to reflect the retired module.

## 2026-08-03

- Updated Promotion Tag logic so SKUs with empty FCST turnover are included when margin and inventory-value thresholds are met.
- Updated source documentation for the Promotion Tag turnover rule.

## 2026-07-30

- Changed the Data import card from Apple Master Data to generic Brand Master Data.
- Added a `Brand` column to the brand master table, template download, and Brand Focus export.
- Brand master imports now replace only brands included in the uploaded file; legacy Apple files without a Brand column default to `Apple`.
- Added a Brand filter to Brand Focus and grouped Brand Focus summaries by brand plus series.
- Kept legacy `apple_master` routes and table naming as compatibility aliases.

## 2026-07-27

- Added third category (`item_third_cate_name`) to Pricing & Promotion CSV export.
- Updated source documentation for the Pricing & Promotion export field set.

## 2026-07-17

- Added warehouse quote display to Brand Focus, using base-table `org_inventory_unit_price` and `org_inventory_unit_price_vat`.
- Added warehouse net and gross quote columns to Brand Focus Excel export.
- Removed Overview and Country Overview from the active sidebar navigation.
- Changed the default landing page to Data Management.
- Removed Overview and Country Overview page sections from `static/index.html`.
- Added frontend guards so legacy Country Overview event handlers do not fail after the page sections were removed.
- Updated `README.md` and `SOURCE_CODE_MODULE_DOCUMENTATION.md` to mark these modules as retired from the active UI.
