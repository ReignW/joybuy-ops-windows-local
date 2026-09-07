#!/usr/bin/env python3
import argparse
import cgi
import csv
import io
import json
import math
import os
import re
import sqlite3
import sys
import threading
import urllib.parse
import webbrowser
import xml.etree.ElementTree as ET
import zipfile
from datetime import date, datetime, timedelta
from http import HTTPStatus
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path


if getattr(sys, "frozen", False):
    ROOT = Path(getattr(sys, "_MEIPASS", Path(sys.executable).resolve().parent))
    local_app_data = os.environ.get("LOCALAPPDATA") or str(Path.home())
    DATA_DIR = Path(os.environ.get("JOYBUY_OPS_DATA_DIR", "")) if os.environ.get("JOYBUY_OPS_DATA_DIR") else Path(local_app_data) / "JoybuyOps" / "data"
else:
    ROOT = Path(__file__).resolve().parent
    DATA_DIR = ROOT / "data"
STATIC_DIR = ROOT / "static"
DB_PATH = DATA_DIR / "joybuy_ops.db"

if getattr(sys, "frozen", False) and (sys.stdout is None or sys.stderr is None):
    log_dir = DATA_DIR.parent / "logs"
    log_dir.mkdir(parents=True, exist_ok=True)
    log_file = open(log_dir / "joybuy_ops.log", "a", encoding="utf-8", buffering=1)
    if sys.stdout is None:
        sys.stdout = log_file
    if sys.stderr is None:
        sys.stderr = log_file

DEFAULT_SETTINGS = {
    "forecast_days": 28,
    "forecast_weight_7": 0.50,
    "forecast_weight_8_14": 0.30,
    "forecast_weight_15_30": 0.20,
    "forecast_floor_ratio": 0.50,
    "forecast_cap_ratio": 3.00,
    "min_effective_days": 3,
    "min_effective_sales": 1,
    "nondirect_margin_floor": -0.10,
    "apple_quote_margin_min": 0.02,
    "price_competitiveness_turnover_days": 90,
    "aged_inventory_days_min": 60,
    "promotion_tag_margin_min": 0.15,
    "promotion_tag_inventory_min": 10000,
    "promotion_tag_turnover_min": 20,
    "hero_inventory_top_percent": 0.10,
    "hero_fcst_sales_top_percent": 0.10,
    "reporting_convergence_weeks": 4,
    "vat_rate": 0.19,
    "soa_expiry_alert_days": 7,
    "price_rounding": "0.99",
}

RISK_LABELS = {
    "missing_sales": {"zh": "缺少有效历史销量", "en": "Insufficient sales history"},
    "price_equals_jd": {"zh": "促销价等于JD价", "en": "Promotion price equals JD price"},
    "missing_margin": {"zh": "近期毛利数据不足", "en": "Insufficient recent margin data"},
    "margin_below_floor": {"zh": "近期毛利低于补货底线", "en": "Recent margin below replenishment floor"},
    "no_quote": {"zh": "无匹配报价，需要寻源", "en": "No matching quote; sourcing required"},
    "designated_quote_unqualified": {
        "zh": "指定供应商无合格报价，需要寻源",
        "en": "No qualified quote from designated supplier; sourcing required",
    },
    "quote_margin_unqualified": {
        "zh": "现有报价毛利不达标，需要寻源",
        "en": "Available quotes miss margin target; sourcing required",
    },
    "missing_price": {"zh": "有货但未设置销售价格", "en": "Inventory available but no selling price"},
    "price_competitiveness_doubt": {
        "zh": "当前价格竞争力存疑",
        "en": "Current price competitiveness is questionable",
    },
    "aged_inventory": {
        "zh": "长库龄库存",
        "en": "Aged inventory",
    },
    "stocked_offshelf": {
        "zh": "有货或在途但未上架",
        "en": "Inventory or in-transit units while not listed",
    },
    "empty_listed": {
        "zh": "无货且无在途但未下架",
        "en": "No inventory or in-transit units while still listed",
    },
    "new_arrival_yesterday": {
        "zh": "昨日刚刚到货",
        "en": "Inventory increased vs previous base import",
    },
    "direct_msrp_mismatch": {"zh": "直供价格不符合MSRP", "en": "Direct-supply price does not match MSRP"},
    "soa_expiry": {"zh": "SOA即将到期", "en": "SOA expires soon"},
    "soa_date_invalid": {"zh": "SOA日期格式异常", "en": "Invalid SOA date"},
}

REASON_LABELS = {
    "direct_soa_msrp": {"zh": "直供且SOA有效，按MSRP", "en": "Direct supply with active SOA: use MSRP"},
    "history_and_margin_floor": {
        "zh": "历史成交价与目标毛利底价取高值",
        "en": "Higher of historical selling price and target-margin floor",
    },
}

PROMOTION_TAG_LABELS = {
    "promotion_candidate": {
        "zh": "推广标签",
        "en": "Promotion Tag",
    },
}

BASE_COLUMNS = [
    "item_sku_id", "item_sku_name", "brandname_en", "brandname_cn",
    "warehouse_id", "warehouse_name", "site", "team_id", "dt_day", "sku_status_cd",
    "item_first_cate_name", "item_second_cate_name",
    "item_third_cate_name", "item_fourth_cate_name",
    "sku_status_name", "canuse_qtty", "stock_qtty", "intransit_qtty",
    "jd_price", "promotion_price", "org_inventory_unit_price",
    "org_inventory_unit_price_vat", "upc", "barcode",
    "purchaser_erp_acct", "saler_erp_acct",
    "sale_qtty_7days", "sale_qtty_14days", "sale_qtty_30days",
    "gmv_7days", "gmv_14days", "gmv_30days",
    "mdse_margin_7days", "mdse_margin_14days", "mdse_margin_30days",
    "onshelf_instock_days_in7days", "onshelf_instock_days_in14days",
    "onshelf_instock_days_in30days",
]

NUMERIC_BASE_COLUMNS = {
    "canuse_qtty", "stock_qtty", "intransit_qtty", "jd_price",
    "promotion_price", "org_inventory_unit_price",
    "org_inventory_unit_price_vat", "sale_qtty_7days",
    "sale_qtty_14days", "sale_qtty_30days", "gmv_7days",
    "gmv_14days", "gmv_30days", "mdse_margin_7days",
    "mdse_margin_14days", "mdse_margin_30days",
    "onshelf_instock_days_in7days",
    "onshelf_instock_days_in14days",
    "onshelf_instock_days_in30days",
}

BASE_FIELD_ALIASES = {
    "item_sku_name": ["item_sku_name", "sku_name", "sku_name_cn"],
    "site": ["site", "country", "country_code", "国家", "站点"],
    "warehouse_id": ["warehouse_id", "warehouse"],
    "warehouse_name": ["warehouse_name"],
    "item_first_cate_name": ["item_first_cate_name", "first_cate_name", "一级类目"],
    "item_second_cate_name": ["item_second_cate_name", "second_cate_name", "二级类目"],
    "item_third_cate_name": ["item_third_cate_name", "third_cate_name", "三级类目"],
    "item_fourth_cate_name": ["item_fourth_cate_name", "fourth_cate_name", "四级类目"],
    "sku_status_name": ["sku_status_name", "sku_status_desc"],
    "intransit_qtty": ["intransit_qtty", "in_transit_quantity", "in_transit_qtty"],
    "promotion_price": ["promotion_price", "promotional_price"],
    "org_inventory_unit_price": ["org_inventory_unit_price", "inventory_unit_price_eur"],
    "org_inventory_unit_price_vat": ["org_inventory_unit_price_vat", "inventory_unit_price_vat_eur"],
    "sale_qtty_7days": ["sale_qtty_7days", "sales_qtty_7d", "sale_qtty_7d"],
    "sale_qtty_14days": ["sale_qtty_14days", "sales_qtty_14d", "sale_qtty_14d"],
    "sale_qtty_30days": ["sale_qtty_30days", "sales_qtty_30d", "sale_qtty_30d"],
    "gmv_7days": ["gmv_7days", "goods_gmv_7d", "gmv_7d"],
    "gmv_14days": ["gmv_14days", "goods_gmv_14d", "gmv_14d"],
    "gmv_30days": ["gmv_30days", "goods_gmv_30d", "gmv_30d"],
    "mdse_margin_7days": ["mdse_margin_7days", "mdse_margin_7d"],
    "mdse_margin_14days": ["mdse_margin_14days", "mdse_margin_14d"],
    "mdse_margin_30days": ["mdse_margin_30days", "mdse_margin_30d"],
    "onshelf_instock_days_in7days": ["onshelf_instock_days_in7days", "onshelf_instock_days_in7d"],
    "onshelf_instock_days_in14days": ["onshelf_instock_days_in14days", "onshelf_instock_days_in14d"],
    "onshelf_instock_days_in30days": [
        "onshelf_instock_days_in30days", "onshelf_instock_days_in30d", "acc_instock_days_30d",
    ],
}

STATUS_NAME_BY_CODE = {"3000": "下柜", "3001": "上柜", "3010": "已删除"}


def now_iso():
    return datetime.now().replace(microsecond=0).isoformat()


def num(value, default=0.0):
    if value is None:
        return default
    text = str(value).strip().replace(",", ".")
    match = re.search(
        r"[-+]?(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][-+]?\d+)?",
        text,
    )
    if not match:
        return default
    try:
        return float(match.group())
    except ValueError:
        return default


def nullable_num(value):
    if value is None or str(value).strip() == "":
        return None
    return num(value, None)


def clean_text(value):
    return str(value or "").strip()


def normalize_date(value):
    text = clean_text(value)
    if not text:
        return ""
    if re.fullmatch(r"\d+(?:\.0+)?", text):
        serial = int(float(text))
        if 20000 <= serial <= 80000:
            return (date(1899, 12, 30) + timedelta(days=serial)).isoformat()
    match = re.match(r"(\d{4})[-/.](\d{1,2})[-/.](\d{1,2})", text)
    if match:
        return date(int(match.group(1)), int(match.group(2)), int(match.group(3))).isoformat()
    match = re.match(r"(\d{1,2})/(\d{1,2})/(\d{2,4})$", text)
    if match:
        year = int(match.group(3))
        if year < 100:
            year += 2000
        return date(year, int(match.group(1)), int(match.group(2))).isoformat()
    match = re.match(r"(\d{1,2})[.](\d{1,2})[.](\d{2,4})$", text)
    if match:
        year = int(match.group(3))
        if year < 100:
            year += 2000
        return date(year, int(match.group(2)), int(match.group(1))).isoformat()
    return text[:10]


def normalize_ean(value):
    text = clean_text(value)
    if not text:
        return ""
    digits = re.sub(r"\D", "", text)
    if not digits:
        return ""
    return digits.lstrip("0") or "0"


def normalize_supplier_name(value):
    return re.sub(r"[\W_]+", "", clean_text(value).casefold(), flags=re.UNICODE)


def extract_eans(*values):
    result = set()
    for value in values:
        for token in re.split(r"[,;|/\s]+", clean_text(value)):
            ean = normalize_ean(token)
            if ean:
                result.add(ean)
    return sorted(result)


def decode_text(data):
    for encoding in ("utf-8-sig", "utf-8", "gb18030", "cp1252", "latin-1"):
        try:
            return data.decode(encoding)
        except UnicodeDecodeError:
            continue
    return data.decode("utf-8", errors="replace")


def parse_csv_bytes(data):
    text = decode_text(data)
    sample = text[:8192]
    try:
        delimiter = csv.Sniffer().sniff(sample, delimiters=",;\t|").delimiter
    except csv.Error:
        delimiter = ","
    # Supplier and base files use standard CSV quoting. Sniffer can incorrectly
    # disable doublequote when product names contain embedded quotation marks.
    return list(csv.reader(
        io.StringIO(text),
        delimiter=delimiter,
        quotechar='"',
        doublequote=True,
        skipinitialspace=False,
    ))


def excel_col_index(ref):
    letters = re.match(r"[A-Z]+", ref or "")
    value = 0
    for char in (letters.group() if letters else "A"):
        value = value * 26 + ord(char) - 64
    return value - 1


def parse_xlsx_workbook(data):
    with zipfile.ZipFile(io.BytesIO(data)) as archive:
        shared = []
        if "xl/sharedStrings.xml" in archive.namelist():
            root = ET.fromstring(archive.read("xl/sharedStrings.xml"))
            for item in root:
                shared.append("".join(node.text or "" for node in item.iter() if node.tag.endswith("}t")))

        workbook = ET.fromstring(archive.read("xl/workbook.xml"))
        rels_root = ET.fromstring(archive.read("xl/_rels/workbook.xml.rels"))
        rels = {rel.attrib["Id"]: rel.attrib["Target"] for rel in rels_root}
        tables = []
        for sheet in (node for node in workbook.iter() if node.tag.endswith("}sheet")):
            name = sheet.attrib.get("name", "")
            rel_id = next(value for key, value in sheet.attrib.items() if key.endswith("}id"))
            target = rels[rel_id]
            sheet_path = target if target.startswith("xl/") else "xl/" + target.lstrip("/")
            root = ET.fromstring(archive.read(sheet_path))

            rows = []
            for row_node in (node for node in root.iter() if node.tag.endswith("}row")):
                row = []
                for cell in (node for node in row_node if node.tag.endswith("}c")):
                    index = excel_col_index(cell.attrib.get("r", "A1"))
                    while len(row) <= index:
                        row.append("")
                    cell_type = cell.attrib.get("t")
                    value_node = next((node for node in cell.iter() if node.tag.endswith("}v")), None)
                    inline_nodes = [node for node in cell.iter() if node.tag.endswith("}t")]
                    raw = value_node.text if value_node is not None else "".join(node.text or "" for node in inline_nodes)
                    if cell_type == "s" and raw:
                        raw = shared[int(raw)]
                    row[index] = raw or ""
                rows.append(row)
            tables.append((name, rows))
        return tables


def parse_xlsx_bytes(data):
    tables = parse_xlsx_workbook(data)
    return tables[0][1] if tables else []


def read_tabular(filename, data):
    suffix = Path(filename).suffix.lower()
    if suffix in (".xlsx", ".xlsm"):
        rows = parse_xlsx_bytes(data)
    elif suffix == ".xls":
        raise ValueError("暂不支持旧版 .xls，请另存为 .xlsx 或 CSV 后导入")
    else:
        rows = parse_csv_bytes(data)
    if not rows:
        raise ValueError("文件为空")
    return rows


def dict_rows(rows):
    headers = [clean_text(value) for value in rows[0]]
    records = []
    for row in rows[1:]:
        if not any(clean_text(value) for value in row):
            continue
        padded = row + [""] * max(0, len(headers) - len(row))
        records.append(dict(zip(headers, padded)))
    return headers, records


def db_connect():
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL")
    conn.execute("PRAGMA foreign_keys=ON")
    return conn


def init_db():
    with db_connect() as conn:
        conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS base_rows (
                id INTEGER PRIMARY KEY,
                item_sku_id TEXT NOT NULL,
                item_sku_name TEXT,
                brandname_en TEXT,
                brandname_cn TEXT,
                warehouse_id TEXT,
                warehouse_name TEXT,
                site TEXT,
                team_id TEXT,
                dt_day TEXT,
                item_first_cate_name TEXT,
                item_second_cate_name TEXT,
                item_third_cate_name TEXT,
                item_fourth_cate_name TEXT,
                sku_status_cd TEXT,
                sku_status_name TEXT,
                canuse_qtty REAL,
                stock_qtty REAL,
                intransit_qtty REAL,
                jd_price REAL,
                promotion_price REAL,
                org_inventory_unit_price REAL,
                org_inventory_unit_price_vat REAL,
                upc TEXT,
                barcode TEXT,
                purchaser_erp_acct TEXT,
                saler_erp_acct TEXT,
                sale_qtty_7days REAL,
                sale_qtty_14days REAL,
                sale_qtty_30days REAL,
                gmv_7days REAL,
                gmv_14days REAL,
                gmv_30days REAL,
                mdse_margin_7days REAL,
                mdse_margin_14days REAL,
                mdse_margin_30days REAL,
                onshelf_instock_days_in7days REAL,
                onshelf_instock_days_in14days REAL,
                onshelf_instock_days_in30days REAL
            );
            CREATE INDEX IF NOT EXISTS idx_base_sku ON base_rows(item_sku_id);
            CREATE INDEX IF NOT EXISTS idx_base_brand ON base_rows(brandname_en);

            CREATE TABLE IF NOT EXISTS base_stock_history (
                snapshot_date TEXT NOT NULL,
                site TEXT NOT NULL,
                sku TEXT NOT NULL,
                canuse_qtty REAL NOT NULL DEFAULT 0,
                stock_qtty REAL NOT NULL DEFAULT 0,
                intransit_qtty REAL NOT NULL DEFAULT 0,
                source_file TEXT,
                imported_at TEXT NOT NULL,
                PRIMARY KEY(snapshot_date, site, sku)
            );
            CREATE INDEX IF NOT EXISTS idx_base_stock_history_sku_site_date
                ON base_stock_history(sku, site, snapshot_date);

            CREATE TABLE IF NOT EXISTS supplier_quotes (
                normalized_ean TEXT NOT NULL,
                original_ean TEXT,
                sku_name TEXT,
                net_price REAL NOT NULL,
                supplier TEXT NOT NULL,
                updated_at TEXT NOT NULL,
                source_file TEXT,
                PRIMARY KEY(normalized_ean, supplier)
            );

            CREATE TABLE IF NOT EXISTS supplier_quote_history (
                id INTEGER PRIMARY KEY,
                normalized_ean TEXT NOT NULL,
                original_ean TEXT,
                sku_name TEXT,
                net_price REAL NOT NULL,
                supplier TEXT NOT NULL,
                observed_at TEXT NOT NULL,
                source_file TEXT
            );
            CREATE INDEX IF NOT EXISTS idx_quote_history_ean_supplier
                ON supplier_quote_history(normalized_ean, supplier, observed_at);

            CREATE TABLE IF NOT EXISTS inventory_aging_rows (
                site TEXT NOT NULL,
                sku TEXT NOT NULL,
                original_ean TEXT,
                normalized_ean TEXT,
                sku_name TEXT,
                brand TEXT,
                third_category TEXT,
                purchaser_erp_acct TEXT,
                saler_erp_acct TEXT,
                canuse_qtty REAL NOT NULL DEFAULT 0,
                stock_qtty REAL NOT NULL DEFAULT 0,
                inventory_amount_vat REAL NOT NULL DEFAULT 0,
                aged_amount_buckets TEXT NOT NULL DEFAULT '{}',
                aged_qty_buckets TEXT NOT NULL DEFAULT '{}',
                aged_amount_total REAL NOT NULL DEFAULT 0,
                aged_qty_total REAL NOT NULL DEFAULT 0,
                source_sheet TEXT,
                source_file TEXT,
                updated_at TEXT NOT NULL,
                PRIMARY KEY(site, sku)
            );
            CREATE INDEX IF NOT EXISTS idx_inventory_aging_sku
                ON inventory_aging_rows(sku);
            CREATE INDEX IF NOT EXISTS idx_inventory_aging_ean
                ON inventory_aging_rows(normalized_ean);

            CREATE TABLE IF NOT EXISTS apple_product_master (
                sku TEXT PRIMARY KEY,
                brand TEXT,
                model TEXT,
                marketing_flag TEXT,
                npi TEXT,
                part_number TEXT,
                normalized_ean TEXT,
                original_ean TEXT,
                description TEXT,
                updated_at TEXT NOT NULL,
                source_file TEXT
            );
            CREATE INDEX IF NOT EXISTS idx_apple_master_ean
                ON apple_product_master(normalized_ean);
            CREATE INDEX IF NOT EXISTS idx_apple_master_model
                ON apple_product_master(model);

            CREATE TABLE IF NOT EXISTS direct_rules (
                brand_key TEXT PRIMARY KEY,
                brand TEXT NOT NULL,
                is_direct INTEGER NOT NULL DEFAULT 0,
                designated_supplier TEXT,
                has_soa INTEGER NOT NULL DEFAULT 0,
                updated_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS soa_rules (
                id INTEGER PRIMARY KEY,
                sku TEXT,
                normalized_ean TEXT,
                original_ean TEXT,
                brand_key TEXT NOT NULL,
                brand TEXT NOT NULL,
                start_date TEXT,
                end_date TEXT,
                soa_amount REAL NOT NULL DEFAULT 0,
                msrp REAL,
                updated_at TEXT NOT NULL,
                source_file TEXT
            );
            CREATE INDEX IF NOT EXISTS idx_soa_brand ON soa_rules(brand_key);
            CREATE INDEX IF NOT EXISTS idx_soa_ean ON soa_rules(normalized_ean);

            CREATE TABLE IF NOT EXISTS settings (
                key TEXT PRIMARY KEY,
                value TEXT NOT NULL,
                updated_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS import_logs (
                id INTEGER PRIMARY KEY,
                import_type TEXT NOT NULL,
                filename TEXT,
                imported_rows INTEGER NOT NULL,
                skipped_rows INTEGER NOT NULL,
                detail TEXT,
                created_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS reporting_periods (
                id INTEGER PRIMARY KEY,
                week_label TEXT NOT NULL UNIQUE,
                created_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS reporting_skus (
                site TEXT NOT NULL,
                sku TEXT NOT NULL,
                ean TEXT,
                sku_name TEXT,
                brand TEXT,
                baseline_sales_delta REAL NOT NULL DEFAULT 0,
                baseline_inventory_delta REAL NOT NULL DEFAULT 0,
                active INTEGER NOT NULL DEFAULT 1,
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL,
                PRIMARY KEY(site, sku)
            );

            CREATE TABLE IF NOT EXISTS reporting_inbound (
                week_label TEXT NOT NULL,
                po_number TEXT NOT NULL DEFAULT '',
                site TEXT NOT NULL,
                sku TEXT NOT NULL,
                received_qty REAL NOT NULL DEFAULT 0,
                source_file TEXT,
                updated_at TEXT NOT NULL,
                PRIMARY KEY(week_label, po_number, site, sku)
            );

            CREATE TABLE IF NOT EXISTS reporting_snapshots (
                period_id INTEGER NOT NULL,
                site TEXT NOT NULL,
                sku TEXT NOT NULL,
                ean TEXT,
                sku_name TEXT,
                brand TEXT,
                actual_inventory REAL NOT NULL DEFAULT 0,
                actual_sales_week REAL NOT NULL DEFAULT 0,
                actual_sales_total REAL NOT NULL DEFAULT 0,
                inbound_week REAL NOT NULL DEFAULT 0,
                inbound_total REAL NOT NULL DEFAULT 0,
                recognized_inbound_week REAL NOT NULL DEFAULT 0,
                pending_inbound_total REAL NOT NULL DEFAULT 0,
                historical_inbound_week REAL NOT NULL DEFAULT 0,
                opening_report_inventory REAL NOT NULL DEFAULT 0,
                report_sales_week REAL NOT NULL DEFAULT 0,
                report_sales_total REAL NOT NULL DEFAULT 0,
                report_inventory REAL NOT NULL DEFAULT 0,
                sales_cap REAL NOT NULL DEFAULT 0,
                auto_sales_week REAL NOT NULL DEFAULT 0,
                auto_report_inventory REAL NOT NULL DEFAULT 0,
                warning_codes TEXT NOT NULL DEFAULT '[]',
                adjusted INTEGER NOT NULL DEFAULT 0,
                updated_at TEXT NOT NULL,
                PRIMARY KEY(period_id, site, sku),
                FOREIGN KEY(period_id) REFERENCES reporting_periods(id)
            );

            CREATE TABLE IF NOT EXISTS reporting_adjustments (
                id INTEGER PRIMARY KEY,
                period_id INTEGER NOT NULL,
                site TEXT NOT NULL,
                sku TEXT NOT NULL,
                old_sales_week REAL NOT NULL,
                new_sales_week REAL NOT NULL,
                old_report_inventory REAL NOT NULL,
                new_report_inventory REAL NOT NULL,
                reason TEXT NOT NULL,
                created_at TEXT NOT NULL,
                FOREIGN KEY(period_id) REFERENCES reporting_periods(id)
            );
            CREATE TABLE IF NOT EXISTS reporting_inbound_allocations (
                period_id INTEGER NOT NULL,
                source_week_label TEXT NOT NULL,
                site TEXT NOT NULL,
                sku TEXT NOT NULL,
                recognized_qty REAL NOT NULL DEFAULT 0,
                updated_at TEXT NOT NULL,
                PRIMARY KEY(period_id, source_week_label, site, sku),
                FOREIGN KEY(period_id) REFERENCES reporting_periods(id)
            );
            CREATE INDEX IF NOT EXISTS idx_reporting_snapshot_period
                ON reporting_snapshots(period_id);
            CREATE INDEX IF NOT EXISTS idx_reporting_inbound_week
                ON reporting_inbound(week_label);
            CREATE INDEX IF NOT EXISTS idx_reporting_allocation_source
                ON reporting_inbound_allocations(source_week_label, site, sku);
            """
        )
        columns = {row["name"] for row in conn.execute("PRAGMA table_info(base_rows)")}
        if "team_id" not in columns:
            conn.execute("ALTER TABLE base_rows ADD COLUMN team_id TEXT")
        if "purchaser_erp_acct" not in columns:
            conn.execute("ALTER TABLE base_rows ADD COLUMN purchaser_erp_acct TEXT")
        if "saler_erp_acct" not in columns:
            conn.execute("ALTER TABLE base_rows ADD COLUMN saler_erp_acct TEXT")
        for column in (
            "item_first_cate_name", "item_second_cate_name",
            "item_third_cate_name", "item_fourth_cate_name",
        ):
            if column not in columns:
                conn.execute(f"ALTER TABLE base_rows ADD COLUMN {column} TEXT")
        conn.execute("CREATE INDEX IF NOT EXISTS idx_base_first_cate ON base_rows(item_first_cate_name)")
        conn.execute("CREATE INDEX IF NOT EXISTS idx_base_third_cate ON base_rows(item_third_cate_name)")
        conn.execute(
            """CREATE TABLE IF NOT EXISTS base_stock_history (
                snapshot_date TEXT NOT NULL,
                site TEXT NOT NULL,
                sku TEXT NOT NULL,
                canuse_qtty REAL NOT NULL DEFAULT 0,
                stock_qtty REAL NOT NULL DEFAULT 0,
                intransit_qtty REAL NOT NULL DEFAULT 0,
                source_file TEXT,
                imported_at TEXT NOT NULL,
                PRIMARY KEY(snapshot_date, site, sku)
            )"""
        )
        conn.execute(
            """CREATE INDEX IF NOT EXISTS idx_base_stock_history_sku_site_date
               ON base_stock_history(sku, site, snapshot_date)"""
        )
        soa_columns = {
            row["name"] for row in conn.execute("PRAGMA table_info(soa_rules)")
        }
        if "sku" not in soa_columns:
            conn.execute("ALTER TABLE soa_rules ADD COLUMN sku TEXT")
        conn.execute("CREATE INDEX IF NOT EXISTS idx_soa_sku ON soa_rules(sku)")
        conn.execute(
            """CREATE TABLE IF NOT EXISTS supplier_quote_history (
                id INTEGER PRIMARY KEY,
                normalized_ean TEXT NOT NULL,
                original_ean TEXT,
                sku_name TEXT,
                net_price REAL NOT NULL,
                supplier TEXT NOT NULL,
                observed_at TEXT NOT NULL,
                source_file TEXT
            )"""
        )
        conn.execute(
            """CREATE INDEX IF NOT EXISTS idx_quote_history_ean_supplier
               ON supplier_quote_history(normalized_ean, supplier, observed_at)"""
        )
        conn.execute(
            """CREATE TABLE IF NOT EXISTS inventory_aging_rows (
                site TEXT NOT NULL,
                sku TEXT NOT NULL,
                original_ean TEXT,
                normalized_ean TEXT,
                sku_name TEXT,
                brand TEXT,
                third_category TEXT,
                purchaser_erp_acct TEXT,
                saler_erp_acct TEXT,
                canuse_qtty REAL NOT NULL DEFAULT 0,
                stock_qtty REAL NOT NULL DEFAULT 0,
                inventory_amount_vat REAL NOT NULL DEFAULT 0,
                aged_amount_buckets TEXT NOT NULL DEFAULT '{}',
                aged_qty_buckets TEXT NOT NULL DEFAULT '{}',
                aged_amount_total REAL NOT NULL DEFAULT 0,
                aged_qty_total REAL NOT NULL DEFAULT 0,
                source_sheet TEXT,
                source_file TEXT,
                updated_at TEXT NOT NULL,
                PRIMARY KEY(site, sku)
            )"""
        )
        conn.execute("CREATE INDEX IF NOT EXISTS idx_inventory_aging_sku ON inventory_aging_rows(sku)")
        conn.execute("CREATE INDEX IF NOT EXISTS idx_inventory_aging_ean ON inventory_aging_rows(normalized_ean)")
        conn.execute(
            """CREATE TABLE IF NOT EXISTS apple_product_master (
                sku TEXT PRIMARY KEY,
                brand TEXT,
                model TEXT,
                marketing_flag TEXT,
                npi TEXT,
                part_number TEXT,
                normalized_ean TEXT,
                original_ean TEXT,
                description TEXT,
                updated_at TEXT NOT NULL,
                source_file TEXT
            )"""
        )
        conn.execute("CREATE INDEX IF NOT EXISTS idx_apple_master_ean ON apple_product_master(normalized_ean)")
        apple_columns = {
            row["name"] for row in conn.execute("PRAGMA table_info(apple_product_master)")
        }
        if "brand" not in apple_columns:
            conn.execute("ALTER TABLE apple_product_master ADD COLUMN brand TEXT")
            conn.execute(
                "UPDATE apple_product_master SET brand = 'Apple' WHERE COALESCE(brand, '') = ''"
            )
        conn.execute("CREATE INDEX IF NOT EXISTS idx_apple_master_brand ON apple_product_master(brand)")
        conn.execute("CREATE INDEX IF NOT EXISTS idx_apple_master_model ON apple_product_master(model)")
        history_count = conn.execute("SELECT COUNT(*) FROM supplier_quote_history").fetchone()[0]
        if history_count == 0:
            conn.execute(
                """INSERT INTO supplier_quote_history(normalized_ean, original_ean, sku_name, net_price,
                                                      supplier, observed_at, source_file)
                   SELECT normalized_ean, original_ean, sku_name, net_price, supplier, updated_at, source_file
                   FROM supplier_quotes"""
            )
        reporting_sku_columns = {
            row["name"] for row in conn.execute("PRAGMA table_info(reporting_skus)")
        }
        if "ean" not in reporting_sku_columns:
            conn.execute("ALTER TABLE reporting_skus ADD COLUMN ean TEXT")
        if "baseline_sales_delta" not in reporting_sku_columns:
            conn.execute(
                "ALTER TABLE reporting_skus ADD COLUMN baseline_sales_delta REAL NOT NULL DEFAULT 0"
            )
        if "baseline_inventory_delta" not in reporting_sku_columns:
            conn.execute(
                "ALTER TABLE reporting_skus ADD COLUMN baseline_inventory_delta REAL NOT NULL DEFAULT 0"
            )
        reporting_snapshot_columns = {
            row["name"] for row in conn.execute("PRAGMA table_info(reporting_snapshots)")
        }
        if "ean" not in reporting_snapshot_columns:
            conn.execute("ALTER TABLE reporting_snapshots ADD COLUMN ean TEXT")
        if "recognized_inbound_week" not in reporting_snapshot_columns:
            conn.execute(
                "ALTER TABLE reporting_snapshots ADD COLUMN recognized_inbound_week REAL NOT NULL DEFAULT 0"
            )
        if "pending_inbound_total" not in reporting_snapshot_columns:
            conn.execute(
                "ALTER TABLE reporting_snapshots ADD COLUMN pending_inbound_total REAL NOT NULL DEFAULT 0"
            )
        if "historical_inbound_week" not in reporting_snapshot_columns:
            conn.execute(
                "ALTER TABLE reporting_snapshots ADD COLUMN historical_inbound_week REAL NOT NULL DEFAULT 0"
            )
        for key, value in DEFAULT_SETTINGS.items():
            conn.execute(
                "INSERT OR IGNORE INTO settings(key, value, updated_at) VALUES (?, ?, ?)",
                (key, json.dumps(value), now_iso()),
            )
        conn.execute(
            "DELETE FROM settings WHERE key='reporting_inbound_noise_ratio'"
        )
        conn.execute(
            "DELETE FROM settings WHERE key IN ('nonapple_quote_margin_min', 'direct_no_soa_margin_min')"
        )


def settings_dict(conn):
    result = dict(DEFAULT_SETTINGS)
    for row in conn.execute("SELECT key, value FROM settings"):
        try:
            result[row["key"]] = json.loads(row["value"])
        except json.JSONDecodeError:
            result[row["key"]] = row["value"]
    return result


def add_log(conn, import_type, filename, imported, skipped, detail):
    conn.execute(
        """INSERT INTO import_logs(import_type, filename, imported_rows, skipped_rows, detail, created_at)
           VALUES (?, ?, ?, ?, ?, ?)""",
        (import_type, filename, imported, skipped, detail, now_iso()),
    )


def clear_quotes(supplier=None):
    supplier = clean_text(supplier)
    with db_connect() as conn:
        if supplier:
            count = conn.execute(
                "SELECT COUNT(*) FROM supplier_quotes WHERE supplier=?",
                (supplier,),
            ).fetchone()[0]
            conn.execute("DELETE FROM supplier_quotes WHERE supplier=?", (supplier,))
            add_log(conn, "quotes_reset", "", 0, count, f"已清除供应商 {supplier} 的 {count} 条报价")
            return {"cleared": count, "supplier": supplier, "message": f"{supplier} 报价已清空"}
        count = conn.execute("SELECT COUNT(*) FROM supplier_quotes").fetchone()[0]
        conn.execute("DELETE FROM supplier_quotes")
        add_log(conn, "quotes_reset", "", 0, count, f"已清除 {count} 条供应商报价")
    return {"cleared": count, "supplier": "", "message": "供应商报价已清空"}


def field_key(value):
    return re.sub(r"[\W_]+", "", clean_text(value).casefold(), flags=re.UNICODE)


def base_header_lookup(headers):
    lookup = {}
    for header in headers:
        key = field_key(header)
        if key and key not in lookup:
            lookup[key] = header
    return lookup


def base_value(record, lookup, column):
    aliases = BASE_FIELD_ALIASES.get(column, [column])
    for alias in [column, *aliases]:
        header = lookup.get(field_key(alias))
        if header is not None:
            value = record.get(header, "")
            if clean_text(value):
                return value
    return ""


def most_common_site(rows):
    counts = {}
    for row in rows:
        site = clean_text(row["site"])
        if site:
            counts[site] = counts.get(site, 0) + 1
    if not counts:
        return ""
    return max(counts.items(), key=lambda item: item[1])[0]


def base_site_context(conn):
    context = {"sku": {}, "team": {}, "erp": {}}
    rows = [dict(row) for row in conn.execute(
        """SELECT item_sku_id, team_id, purchaser_erp_acct, saler_erp_acct, site
           FROM base_rows WHERE COALESCE(site, '') <> ''"""
    )]
    grouped = {"sku": {}, "team": {}, "erp": {}}
    for row in rows:
        site = clean_text(row.get("site"))
        grouped["sku"].setdefault(clean_text(row.get("item_sku_id")), []).append({"site": site})
        grouped["team"].setdefault(clean_text(row.get("team_id")), []).append({"site": site})
        for erp_field in ("purchaser_erp_acct", "saler_erp_acct"):
            grouped["erp"].setdefault(clean_text(row.get(erp_field)).casefold(), []).append({"site": site})
    for scope, groups in grouped.items():
        for key, group in groups.items():
            if key:
                context[scope][key] = most_common_site(group)
    return context


def infer_site(record, context):
    site = clean_text(record.get("site"))
    if site:
        return site
    team = clean_text(record.get("team_id"))
    match = re.match(r"^([A-Z]{2,}[0-9]*)[-_]", team)
    if match:
        return match.group(1)
    sku = clean_text(record.get("item_sku_id"))
    if sku and context["sku"].get(sku):
        return context["sku"][sku]
    if team and context["team"].get(team):
        return context["team"][team]
    for erp_field in ("saler_erp_acct", "purchaser_erp_acct"):
        erp = clean_text(record.get(erp_field)).casefold()
        if erp and context["erp"].get(erp):
            return context["erp"][erp]
    return "UNKNOWN"


def normalize_base_record(raw_record, lookup, context):
    record = {}
    for column in BASE_COLUMNS:
        record[column] = base_value(raw_record, lookup, column)
    status_code = clean_text(record.get("sku_status_cd"))
    if not clean_text(record.get("sku_status_name")) and status_code in STATUS_NAME_BY_CODE:
        record["sku_status_name"] = STATUS_NAME_BY_CODE[status_code]
    record["site"] = infer_site(record, context)
    instock_30 = nullable_num(record.get("onshelf_instock_days_in30days"))
    if instock_30 is not None:
        if not clean_text(record.get("onshelf_instock_days_in7days")):
            record["onshelf_instock_days_in7days"] = min(instock_30, 7)
        if not clean_text(record.get("onshelf_instock_days_in14days")):
            record["onshelf_instock_days_in14days"] = min(instock_30, 14)
    return record


def base_snapshot_date(record):
    snapshot = normalize_date(record.get("dt_day"))
    if re.match(r"\d{4}-\d{2}-\d{2}$", snapshot):
        return snapshot
    return date.today().isoformat()


def store_base_stock_snapshots(conn, records, source_file, imported_at=None):
    stamp = imported_at or now_iso()
    snapshots = {}
    for record in records:
        sku = clean_text(record.get("item_sku_id"))
        site = clean_text(record.get("site"))
        if not sku or not site:
            continue
        key = (base_snapshot_date(record), site, sku)
        item = snapshots.setdefault(
            key,
            {
                "canuse_qtty": 0.0,
                "stock_qtty": 0.0,
                "intransit_qtty": 0.0,
            },
        )
        item["canuse_qtty"] += num(record.get("canuse_qtty"))
        item["stock_qtty"] += num(record.get("stock_qtty"))
        item["intransit_qtty"] += num(record.get("intransit_qtty"))
    for (snapshot_date, site, sku), item in snapshots.items():
        conn.execute(
            """
            INSERT INTO base_stock_history(
                snapshot_date, site, sku, canuse_qtty, stock_qtty,
                intransit_qtty, source_file, imported_at
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            ON CONFLICT(snapshot_date, site, sku) DO UPDATE SET
                canuse_qtty=excluded.canuse_qtty,
                stock_qtty=excluded.stock_qtty,
                intransit_qtty=excluded.intransit_qtty,
                source_file=excluded.source_file,
                imported_at=excluded.imported_at
            """,
            (
                snapshot_date,
                site,
                sku,
                item["canuse_qtty"],
                item["stock_qtty"],
                item["intransit_qtty"],
                source_file,
                stamp,
            ),
        )
    return len(snapshots)


def current_base_snapshot_date(rows):
    dates = [
        normalize_date(row.get("dt_day"))
        for row in rows
        if re.match(r"\d{4}-\d{2}-\d{2}$", normalize_date(row.get("dt_day")))
    ]
    return max(dates) if dates else ""


def stock_increase_lookup(conn, rows):
    current_date = current_base_snapshot_date(rows)
    if not current_date:
        return {}
    previous_row = conn.execute(
        """
        SELECT MAX(snapshot_date) AS snapshot_date
        FROM base_stock_history
        WHERE snapshot_date < ?
        """,
        (current_date,),
    ).fetchone()
    previous_date = clean_text(previous_row["snapshot_date"] if previous_row else "")
    if not previous_date:
        return {}
    current = {
        (row["site"], row["sku"]): row
        for row in conn.execute(
            """
            SELECT site, sku, canuse_qtty, stock_qtty, intransit_qtty
            FROM base_stock_history
            WHERE snapshot_date = ?
            """,
            (current_date,),
        )
    }
    previous = {
        (row["site"], row["sku"]): row
        for row in conn.execute(
            """
            SELECT site, sku, canuse_qtty, stock_qtty, intransit_qtty
            FROM base_stock_history
            WHERE snapshot_date = ?
            """,
            (previous_date,),
        )
    }
    lookup = {}
    base_keys = {
        (clean_text(row.get("site")), clean_text(row.get("item_sku_id")))
        for row in rows
        if clean_text(row.get("site")) and clean_text(row.get("item_sku_id"))
    }
    for key in base_keys:
        current_item = current.get(key)
        previous_item = previous.get(key)
        if not current_item or not previous_item:
            continue
        current_canuse = num(current_item["canuse_qtty"])
        previous_canuse = num(previous_item["canuse_qtty"])
        delta = current_canuse - previous_canuse
        if delta > 0:
            lookup[key] = {
                "current_date": current_date,
                "previous_date": previous_date,
                "current_canuse": current_canuse,
                "previous_canuse": previous_canuse,
                "delta": delta,
            }
    return lookup


def import_base(filename, data):
    rows = read_tabular(filename, data)
    headers = [clean_text(value) for value in rows[0]]
    lookup = base_header_lookup(headers)
    missing = [
        column for column in ("item_sku_id", "item_sku_name")
        if not any(field_key(alias) in lookup for alias in [column, *BASE_FIELD_ALIASES.get(column, [])])
    ]
    if missing:
        raise ValueError("底表缺少必要字段或兼容别名：" + ", ".join(missing))
    raw_records = []
    structural_skipped = 0
    for row in rows[1:]:
        if not any(clean_text(value) for value in row):
            continue
        if len(row) > len(headers):
            structural_skipped += 1
            continue
        padded = row + [""] * (len(headers) - len(row))
        raw_records.append(dict(zip(headers, padded)))
    if structural_skipped:
        raise ValueError(
            f"底表有 {structural_skipped} 行列数超过表头，已拒绝本次导入，请检查CSV引号或分隔符"
        )
    imported = 0
    skipped = 0
    normalized_records = []
    placeholders = ",".join("?" for _ in BASE_COLUMNS)
    with db_connect() as conn:
        site_context = base_site_context(conn)
        conn.execute("DELETE FROM base_rows")
        unknown_site = 0
        stamp = now_iso()
        for raw_record in raw_records:
            record = normalize_base_record(raw_record, lookup, site_context)
            sku = clean_text(record.get("item_sku_id"))
            if not sku:
                skipped += 1
                continue
            if clean_text(record.get("site")) == "UNKNOWN":
                unknown_site += 1
            values = []
            for column in BASE_COLUMNS:
                value = record.get(column, "")
                if column in NUMERIC_BASE_COLUMNS:
                    values.append(nullable_num(value))
                else:
                    values.append(clean_text(value))
            conn.execute(
                f"INSERT INTO base_rows({','.join(BASE_COLUMNS)}) VALUES ({placeholders})",
                values,
            )
            normalized_records.append(record)
            imported += 1
        snapshot_count = store_base_stock_snapshots(conn, normalized_records, filename, stamp)
        detail = "底表已整表替换；已启用字段兼容映射"
        if unknown_site:
            detail += f"；{unknown_site} 行未能识别国家，已标记 UNKNOWN"
        detail += f"；库存快照 {snapshot_count} 条"
        add_log(conn, "base", filename, imported, skipped, detail)
    return {"imported": imported, "skipped": skipped, "message": "底表已更新"}


def import_quotes(filename, data):
    rows = read_tabular(filename, data)
    if len(rows[0]) < 4:
        raise ValueError("供应商报价表至少需要四列")
    imported = 0
    skipped = 0
    stamp = now_iso()
    with db_connect() as conn:
        for row in rows[1:]:
            if not any(clean_text(value) for value in row):
                skipped += 1
                continue
            if len(row) < 4:
                skipped += 1
                continue
            ean_raw, sku_name, price_raw, supplier = row[:4]
            ean = normalize_ean(ean_raw)
            supplier = clean_text(supplier)
            price = nullable_num(price_raw)
            if not ean or not supplier or price is None:
                skipped += 1
                continue
            conn.execute(
                """
                INSERT INTO supplier_quotes(normalized_ean, original_ean, sku_name, net_price,
                                            supplier, updated_at, source_file)
                VALUES (?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(normalized_ean, supplier) DO UPDATE SET
                    original_ean=excluded.original_ean,
                    sku_name=excluded.sku_name,
                    net_price=excluded.net_price,
                    updated_at=excluded.updated_at,
                    source_file=excluded.source_file
                """,
                (ean, clean_text(ean_raw), clean_text(sku_name), price, supplier, stamp, filename),
            )
            conn.execute(
                """
                INSERT INTO supplier_quote_history(normalized_ean, original_ean, sku_name, net_price,
                                                   supplier, observed_at, source_file)
                VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (ean, clean_text(ean_raw), clean_text(sku_name), price, supplier, stamp, filename),
            )
            imported += 1
        add_log(conn, "quotes", filename, imported, skipped, "相同EAN和供应商覆盖，其余报价保留")
    return {"imported": imported, "skipped": skipped, "message": "供应商报价已更新"}


def record_pick(record, *names):
    normalized = {field_key(key): value for key, value in record.items()}
    for name in names:
        key = field_key(name)
        if key in normalized:
            return normalized[key]
    return ""


def read_tabular_tables(filename, data):
    suffix = Path(filename).suffix.lower()
    if suffix in (".xlsx", ".xlsm"):
        return parse_xlsx_workbook(data)
    if suffix == ".xls":
        raise ValueError("暂不支持旧版 .xls，请另存为 .xlsx 或 CSV 后导入")
    return [("", parse_csv_bytes(data))]


def aging_bucket_from_header(header, kind):
    text = clean_text(header)
    lower = text.casefold()
    prefix = "amt" if kind == "amount" else "qty"
    match = re.fullmatch(rf"aged_{prefix}_(\d+)_(\d+)", lower)
    if match:
        return {"label": f"{match.group(1)}-{match.group(2)}", "lower": int(match.group(1))}
    match = re.fullmatch(rf"aged_{prefix}_over_(\d+)", lower)
    if match:
        return {"label": f"{match.group(1)}+", "lower": int(match.group(1))}
    if kind == "amount":
        match = re.fullmatch(r"可用库存(\d+)天以上库龄金额", text)
        if match and int(match.group(1)) >= 365:
            return {"label": f"{match.group(1)}+", "lower": int(match.group(1))}
    return None


def inventory_aging_sheet_score(sheet_name, headers):
    header_keys = {field_key(header) for header in headers if clean_text(header)}
    has_sku = any(field_key(alias) in header_keys for alias in ("SKU_ID", "SKU", "item_sku_id"))
    amount_buckets = [
        header for header in headers
        if aging_bucket_from_header(header, "amount")
    ]
    if not has_sku or not amount_buckets:
        return 0
    score = len(amount_buckets) * 3
    name = clean_text(sheet_name).casefold()
    if "库存底表" in name or "inventory" in name:
        score += 20
    if "98" in name:
        score += 5
    for marker in ("库存数据问题", "库龄桶与可用库存金额差异", "可用库存库龄桶总金额"):
        if field_key(marker) in header_keys:
            score += 2
    return score


def pick_inventory_aging_table(filename, data):
    candidates = []
    for sheet_name, rows in read_tabular_tables(filename, data):
        if not rows:
            continue
        headers = [clean_text(value) for value in rows[0]]
        score = inventory_aging_sheet_score(sheet_name, headers)
        if score:
            candidates.append((score, sheet_name, rows))
    if not candidates:
        raise ValueError("未识别到库存库龄底表：需要包含 SKU_ID/SKU 和 Aged_Amt_* 库龄金额字段")
    candidates.sort(key=lambda item: item[0], reverse=True)
    return candidates[0][1], candidates[0][2]


def import_inventory_aging(filename, data):
    sheet_name, rows = pick_inventory_aging_table(filename, data)
    headers, records = dict_rows(rows)
    amount_headers = [
        (header, aging_bucket_from_header(header, "amount"))
        for header in headers
        if aging_bucket_from_header(header, "amount")
    ]
    qty_headers = [
        (header, aging_bucket_from_header(header, "qty"))
        for header in headers
        if aging_bucket_from_header(header, "qty")
    ]
    site_context = {}
    imported = skipped = 0
    aggregated = {}
    stamp = now_iso()
    with db_connect() as conn:
        site_context = base_site_context(conn)
    for record in records:
        sku = clean_text(record_pick(record, "SKU_ID", "SKU", "item_sku_id", "ERP"))
        if not sku:
            skipped += 1
            continue
        site = clean_text(record_pick(record, "站点代码", "site", "country", "国家", "站点"))
        if not site:
            site = infer_site({"item_sku_id": sku, "site": "", "team_id": ""}, site_context)
        original_ean = clean_text(record_pick(record, "UPC", "EAN", "Barcode", "条码"))
        eans = extract_eans(original_ean)
        key = (site or "UNKNOWN", sku)
        item = aggregated.setdefault(key, {
            "site": site or "UNKNOWN",
            "sku": sku,
            "original_ean": original_ean,
            "normalized_ean": eans[0] if eans else "",
            "sku_name": clean_text(record_pick(record, "SKU名称", "SKU中文名称", "SKU Name", "Name", "item_sku_name")),
            "brand": clean_text(record_pick(record, "品牌", "Brand", "brandname_en", "brandname_cn")),
            "third_category": clean_text(record_pick(record, "三级类目", "Third Category", "item_third_cate_name")),
            "purchaser_erp_acct": clean_text(record_pick(record, "采购ERP", "purchaser_erp_acct")),
            "saler_erp_acct": clean_text(record_pick(record, "销售ERP", "saler_erp_acct")),
            "canuse_qtty": 0.0,
            "stock_qtty": 0.0,
            "inventory_amount_vat": 0.0,
            "amount_buckets": {},
            "qty_buckets": {},
        })
        item["canuse_qtty"] += num(record_pick(record, "可用库存件数", "canuse_qtty"))
        item["stock_qtty"] += num(record_pick(record, "物理库存件数", "stock_qtty"))
        item["inventory_amount_vat"] += num(record_pick(record, "可用库存含税金额_EUR", "库存含税金额_EUR", "inventory_amount_vat"))
        for header, bucket in amount_headers:
            label = bucket["label"]
            item["amount_buckets"][label] = item["amount_buckets"].get(label, 0.0) + num(record.get(header))
        for header, bucket in qty_headers:
            label = bucket["label"]
            item["qty_buckets"][label] = item["qty_buckets"].get(label, 0.0) + num(record.get(header))
    with db_connect() as conn:
        old_count = conn.execute("SELECT COUNT(*) FROM inventory_aging_rows").fetchone()[0]
        conn.execute("DELETE FROM inventory_aging_rows")
        for item in aggregated.values():
            amount_total = sum(item["amount_buckets"].values())
            qty_total = sum(item["qty_buckets"].values())
            conn.execute(
                """
                INSERT INTO inventory_aging_rows(
                    site, sku, original_ean, normalized_ean, sku_name, brand, third_category,
                    purchaser_erp_acct, saler_erp_acct, canuse_qtty, stock_qtty,
                    inventory_amount_vat, aged_amount_buckets, aged_qty_buckets,
                    aged_amount_total, aged_qty_total, source_sheet, source_file, updated_at
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    item["site"], item["sku"], item["original_ean"], item["normalized_ean"],
                    item["sku_name"], item["brand"], item["third_category"],
                    item["purchaser_erp_acct"], item["saler_erp_acct"],
                    item["canuse_qtty"], item["stock_qtty"], item["inventory_amount_vat"],
                    json.dumps(item["amount_buckets"], ensure_ascii=False),
                    json.dumps(item["qty_buckets"], ensure_ascii=False),
                    amount_total, qty_total, sheet_name, filename, stamp,
                ),
            )
            imported += 1
        add_log(
            conn,
            "inventory_aging",
            filename,
            imported,
            skipped,
            f"整表替换；自动识别工作表：{sheet_name or 'CSV'}；替换旧库龄记录 {old_count} 条",
        )
    return {
        "imported": imported,
        "skipped": skipped,
        "message": f"库存库龄底表已更新（识别工作表：{sheet_name or 'CSV'}）",
    }


def import_apple_master(filename, data):
    rows = read_tabular(filename, data)
    headers, records = dict_rows(rows)
    if not headers:
        raise ValueError("品牌主数据文件为空")
    imported = skipped = 0
    stamp = now_iso()
    normalized_records = []
    affected_brands = set()
    for record in records:
        sku = clean_text(record_pick(record, "SKU-更新版", "SKU", "ERP", "item_sku_id"))
        if not sku:
            skipped += 1
            continue
        brand = clean_text(record_pick(record, "Brand", "品牌", "brand", "Brand Name")) or "Apple"
        original_ean = clean_text(record_pick(record, "UPC/EAN", "EAN", "UPC", "Barcode"))
        normalized_records.append({
            "sku": sku,
            "brand": brand,
            "model": clean_text(record_pick(record, "model", "Model", "Series", "系列")),
            "marketing_flag": clean_text(record_pick(record, "Marketing Flag", "marketing_flag", "Sub Series", "子系列")),
            "npi": clean_text(record_pick(record, "NPI")),
            "part_number": clean_text(record_pick(record, "Part Number", "PartNumber", "MPN")),
            "normalized_ean": normalize_ean(original_ean) or None,
            "original_ean": original_ean or None,
            "description": clean_text(record_pick(record, "Description", "SKU Name", "Name", "名称")),
        })
        affected_brands.add(brand.casefold())
    with db_connect() as conn:
        old_count = conn.execute("SELECT COUNT(*) FROM apple_product_master").fetchone()[0]
        deleted = 0
        for brand_key in affected_brands:
            deleted += conn.execute(
                "DELETE FROM apple_product_master WHERE LOWER(COALESCE(brand, 'Apple')) = ?",
                (brand_key,),
            ).rowcount
        for record in normalized_records:
            conn.execute(
                """
                INSERT INTO apple_product_master(sku, brand, model, marketing_flag, npi, part_number,
                                                 normalized_ean, original_ean, description,
                                                 updated_at, source_file)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(sku) DO UPDATE SET
                    brand=excluded.brand,
                    model=excluded.model,
                    marketing_flag=excluded.marketing_flag,
                    npi=excluded.npi,
                    part_number=excluded.part_number,
                    normalized_ean=excluded.normalized_ean,
                    original_ean=excluded.original_ean,
                    description=excluded.description,
                    updated_at=excluded.updated_at,
                    source_file=excluded.source_file
                """,
                (
                    record["sku"],
                    record["brand"],
                    record["model"],
                    record["marketing_flag"],
                    record["npi"],
                    record["part_number"],
                    record["normalized_ean"],
                    record["original_ean"],
                    record["description"],
                    stamp,
                    filename,
                ),
            )
            imported += 1
        affected_label = ", ".join(sorted({item["brand"] for item in normalized_records}, key=str.casefold)) or "None"
        add_log(
            conn,
            "brand_master",
            filename,
            imported,
            skipped,
            f"品牌主数据已更新；影响品牌：{affected_label}；删除旧记录 {deleted} 条；导入前总记录 {old_count} 条",
        )
    return {"imported": imported, "skipped": skipped, "message": "品牌主数据已更新"}


def yes_no(value):
    text = clean_text(value).lower()
    return 1 if text in {"1", "yes", "y", "true", "是", "直供", "有"} else 0


def import_direct_rules(filename, data):
    rows = read_tabular(filename, data)
    headers, records = dict_rows(rows)
    required = ["品牌", "是否直供", "指定供应商", "是否有SOA"]
    if not all(name in headers for name in required):
        raise ValueError("直供规则模板字段必须为：" + "、".join(required))
    imported = skipped = 0
    stamp = now_iso()
    with db_connect() as conn:
        old_count = conn.execute("SELECT COUNT(*) FROM direct_rules").fetchone()[0]
        conn.execute("DELETE FROM direct_rules")
        for record in records:
            brand = clean_text(record.get("品牌"))
            if not brand:
                skipped += 1
                continue
            conn.execute(
                """
                INSERT INTO direct_rules(brand_key, brand, is_direct, designated_supplier, has_soa, updated_at)
                VALUES (?, ?, ?, ?, ?, ?)
                ON CONFLICT(brand_key) DO UPDATE SET
                    brand=excluded.brand,
                    is_direct=excluded.is_direct,
                    designated_supplier=excluded.designated_supplier,
                    has_soa=excluded.has_soa,
                    updated_at=excluded.updated_at
                """,
                (brand.casefold(), brand, yes_no(record.get("是否直供")),
                 clean_text(record.get("指定供应商")), yes_no(record.get("是否有SOA")), stamp),
            )
            imported += 1
        add_log(conn, "direct", filename, imported, skipped, f"整表替换，已删除旧规则 {old_count} 条")
    return {"imported": imported, "skipped": skipped, "message": "直供规则已整表替换"}


def import_soa(filename, data):
    rows = read_tabular(filename, data)
    headers, records = dict_rows(rows)
    required = ["品牌", "SOA开始时间", "SOA结束时间", "SOA金额", "MSRP"]
    if not all(name in headers for name in required):
        raise ValueError("SOA模板字段必须为：" + "、".join(required))
    if "SKU" not in headers and "EAN" not in headers:
        raise ValueError("SOA模板必须包含 SKU 或 EAN 至少一个字段")
    prepared = []
    skipped = 0
    brands = set()
    for record in records:
        brand = clean_text(record.get("品牌"))
        sku = clean_text(record.get("SKU"))
        original_ean = clean_text(record.get("EAN"))
        normalized_ean = normalize_ean(original_ean)
        if not brand or (not sku and not normalized_ean):
            skipped += 1
            continue
        item = {
            "brand": brand,
            "brand_key": brand.casefold(),
            "sku": sku,
            "original_ean": original_ean,
            "normalized_ean": normalized_ean,
            "start_date": normalize_date(record.get("SOA开始时间")),
            "end_date": normalize_date(record.get("SOA结束时间")),
            "soa_amount": num(record.get("SOA金额"), 0),
            "msrp": nullable_num(record.get("MSRP")),
        }
        prepared.append(item)
        brands.add(item["brand_key"])
    stamp = now_iso()
    with db_connect() as conn:
        if brands:
            conn.executemany("DELETE FROM soa_rules WHERE brand_key=?", [(brand,) for brand in brands])
        for item in prepared:
            conn.execute(
                """
                INSERT INTO soa_rules(sku, normalized_ean, original_ean, brand_key, brand,
                                      start_date, end_date, soa_amount, msrp, updated_at, source_file)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (item["sku"] or None, item["normalized_ean"] or None, item["original_ean"] or None,
                 item["brand_key"], item["brand"],
                 item["start_date"], item["end_date"], item["soa_amount"], item["msrp"],
                 stamp, filename),
            )
        add_log(conn, "soa", filename, len(prepared), skipped,
                f"已替换 {len(brands)} 个品牌的全部SOA；支持SKU或EAN匹配")
    return {
        "imported": len(prepared), "skipped": skipped, "brands_replaced": len(brands),
        "message": f"SOA已更新，替换 {len(brands)} 个品牌",
    }


def template_csv(kind):
    if kind == "base":
        sample = {
            "item_sku_id": "10000001",
            "item_sku_name": "Demo SKU Name",
            "brandname_en": "Apple",
            "brandname_cn": "Apple",
            "warehouse_id": "1",
            "warehouse_name": "DE Warehouse",
            "site": "DE",
            "team_id": "DE-Team",
            "dt_day": "2026-09-07",
            "sku_status_cd": "3001",
            "item_first_cate_name": "Electronics",
            "item_second_cate_name": "Mobile",
            "item_third_cate_name": "Smartphones",
            "item_fourth_cate_name": "Smartphones",
            "sku_status_name": "上柜",
            "canuse_qtty": "10",
            "stock_qtty": "10",
            "intransit_qtty": "5",
            "jd_price": "699.00",
            "promotion_price": "679.00",
            "org_inventory_unit_price": "500.00",
            "org_inventory_unit_price_vat": "595.00",
            "upc": "0123456789012",
            "barcode": "0123456789012;1234567890123",
            "purchaser_erp_acct": "buyer_erp",
            "saler_erp_acct": "seller_erp",
            "sale_qtty_7days": "5",
            "sale_qtty_14days": "8",
            "sale_qtty_30days": "15",
            "gmv_7days": "3395",
            "gmv_14days": "5432",
            "gmv_30days": "10185",
            "mdse_margin_7days": "300",
            "mdse_margin_14days": "480",
            "mdse_margin_30days": "900",
            "onshelf_instock_days_in7days": "7",
            "onshelf_instock_days_in14days": "14",
            "onshelf_instock_days_in30days": "30",
        }
        rows = [
            BASE_COLUMNS,
            [sample.get(column, "") for column in BASE_COLUMNS],
        ]
    elif kind == "quotes":
        rows = [
            ["EAN", "SKU Name", "Net Purchase Price", "Supplier"],
            ["0123456789012", "Demo SKU Name", "500.00", "Demo Supplier"],
        ]
    elif kind in {"brand_master", "brand_master_template", "apple_master_template"}:
        rows = [
            ["Brand", "SKU-更新版", "model", "Marketing Flag", "NPI", "Part Number", "UPC/EAN", "Description"],
            ["Apple", "10000001", "iPhone", "iPhone 17", "NPI", "MG000ZD/A", "0123456789012", "Demo iPhone SKU"],
        ]
    elif kind in {"direct", "direct_template"}:
        rows = [
            ["品牌", "是否直供", "指定供应商", "是否有SOA"],
            ["Apple", "是", "示例供应商", "是"],
            ["Sony", "否", "", "否"],
        ]
    elif kind == "soa":
        rows = [
            ["SKU", "EAN", "品牌", "SOA开始时间", "SOA结束时间", "SOA金额", "MSRP"],
            ["10000001", "", "Apple", "2026-06-01", "2026-06-30", "5.00", "89.00"],
            ["", "045496313814", "Nintendo", "2026-06-01", "2026-06-30", "3.00", "59.00"],
        ]
    elif kind in {"reporting_baseline", "reporting_inbound"}:
        raise ValueError("Brand Reporting has been retired")
    else:
        raise ValueError("未知模板")
    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerows(rows)
    return ("\ufeff" + output.getvalue()).encode("utf-8")


def current_direct_rules_csv(conn):
    rows = [["品牌", "是否直供", "指定供应商", "是否有SOA"]]
    for row in conn.execute(
        "SELECT brand, is_direct, designated_supplier, has_soa FROM direct_rules ORDER BY LOWER(brand)"
    ):
        rows.append([
            row["brand"],
            "是" if row["is_direct"] else "否",
            row["designated_supplier"] or "",
            "是" if row["has_soa"] else "否",
        ])
    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerows(rows)
    return ("\ufeff" + output.getvalue()).encode("utf-8")


def current_apple_master_csv(conn):
    rows = [["Brand", "SKU-更新版", "model", "Marketing Flag", "NPI", "Part Number", "UPC/EAN", "Description"]]
    for row in conn.execute(
        """SELECT sku, brand, model, marketing_flag, npi, part_number, original_ean, description
           FROM apple_product_master
           ORDER BY LOWER(COALESCE(brand, 'Apple')), LOWER(COALESCE(model, '')), LOWER(COALESCE(marketing_flag, '')), sku"""
    ):
        rows.append([
            row["brand"] or "Apple",
            row["sku"] or "",
            row["model"] or "",
            row["marketing_flag"] or "",
            row["npi"] or "",
            row["part_number"] or "",
            row["original_ean"] or "",
            row["description"] or "",
        ])
    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerows(rows)
    return ("\ufeff" + output.getvalue()).encode("utf-8")


def record_value(record, *names):
    normalized = {
        clean_text(key).casefold().replace(" ", "").replace("_", ""): value
        for key, value in record.items()
    }
    for name in names:
        key = clean_text(name).casefold().replace(" ", "").replace("_", "")
        if key in normalized:
            return normalized[key]
    return ""


def normalize_week_label(value):
    text = clean_text(value)
    if not text:
        return ""
    if re.fullmatch(r"\d+(?:\.0+)?", text):
        return f"{date.today().year}-W{int(float(text)):02d}"
    match = re.fullmatch(r"(\d{4})[- /]?W?(\d{1,2})", text, re.I)
    if match:
        return f"{match.group(1)}-W{int(match.group(2)):02d}"
    return text


def ensure_reporting_period(conn, week_label):
    week_label = normalize_week_label(week_label)
    if not week_label:
        raise ValueError("缺少周次")
    conn.execute(
        "INSERT OR IGNORE INTO reporting_periods(week_label, created_at) VALUES (?, ?)",
        (week_label, now_iso()),
    )
    return conn.execute(
        "SELECT id, week_label FROM reporting_periods WHERE week_label=?",
        (week_label,),
    ).fetchone()


def import_reporting_baseline(filename, data):
    headers, records = dict_rows(read_tabular(filename, data))
    required = [
        "周次", "国家", "SKU", "EAN", "SKU名称", "品牌",
        "上周报数库存", "上周实际库存",
        "上周一周报数销售", "上周一周实际销售",
    ]
    missing = [label for label in required if label not in headers]
    if missing:
        raise ValueError("报数基线缺少字段：" + "、".join(missing))
    imported = 0
    skipped = 0
    stamp = now_iso()
    with db_connect() as conn:
        for record in records:
            week = normalize_week_label(record.get("周次"))
            site = clean_text(record.get("国家"))
            sku = clean_text(record.get("SKU"))
            if not week or not site or not sku:
                skipped += 1
                continue
            period = ensure_reporting_period(conn, week)
            name = clean_text(record.get("SKU名称"))
            brand = clean_text(record.get("品牌"))
            ean = clean_text(record.get("EAN"))
            report_inventory = num(record.get("上周报数库存"))
            actual_inventory = num(record.get("上周实际库存"))
            report_sales_week = num(record.get("上周一周报数销售"))
            actual_sales_week = num(record.get("上周一周实际销售"))
            sales_delta = report_sales_week - actual_sales_week
            inventory_delta = report_inventory - actual_inventory
            opening_report_inventory = report_inventory + report_sales_week
            warnings = []
            conn.execute(
                """INSERT INTO reporting_skus(
                     site, sku, ean, sku_name, brand,
                     baseline_sales_delta, baseline_inventory_delta,
                     active, created_at, updated_at)
                   VALUES (?, ?, ?, ?, ?, ?, ?, 1, ?, ?)
                   ON CONFLICT(site, sku) DO UPDATE SET
                     ean=excluded.ean, sku_name=excluded.sku_name, brand=excluded.brand,
                     baseline_sales_delta=excluded.baseline_sales_delta,
                     baseline_inventory_delta=excluded.baseline_inventory_delta,
                     active=1, updated_at=excluded.updated_at""",
                (
                    site, sku, ean, name, brand, sales_delta, inventory_delta,
                    stamp, stamp,
                ),
            )
            conn.execute(
                """INSERT INTO reporting_snapshots(
                     period_id, site, sku, ean, sku_name, brand, actual_inventory,
                     actual_sales_week, actual_sales_total, inbound_week, inbound_total,
                     opening_report_inventory, report_sales_week, report_sales_total,
                     report_inventory, sales_cap, auto_sales_week,
                     auto_report_inventory, warning_codes, adjusted, updated_at)
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, 0, 0, ?, ?, ?, ?, ?, ?, ?, ?, 0, ?)
                   ON CONFLICT(period_id, site, sku) DO UPDATE SET
                     ean=excluded.ean, sku_name=excluded.sku_name, brand=excluded.brand,
                     actual_inventory=excluded.actual_inventory,
                     actual_sales_week=excluded.actual_sales_week,
                     actual_sales_total=excluded.actual_sales_total,
                     inbound_total=excluded.inbound_total,
                     opening_report_inventory=excluded.opening_report_inventory,
                     report_sales_week=excluded.report_sales_week,
                     report_sales_total=excluded.report_sales_total,
                     report_inventory=excluded.report_inventory,
                     sales_cap=excluded.sales_cap,
                     auto_sales_week=excluded.auto_sales_week,
                     auto_report_inventory=excluded.auto_report_inventory,
                     warning_codes=excluded.warning_codes,
                     updated_at=excluded.updated_at""",
                (
                    period["id"], site, sku, ean, name, brand, actual_inventory,
                    actual_sales_week, 0, opening_report_inventory,
                    report_sales_week, 0, report_inventory,
                    opening_report_inventory, report_sales_week, report_inventory,
                    json.dumps(warnings), stamp,
                ),
            )
            imported += 1
        add_log(conn, "reporting_baseline", filename, imported, skipped,
                "报数基线及SKU清单已更新")
    return {"imported": imported, "skipped": skipped, "message": "报数基线已导入"}


def import_reporting_inbound(filename, data):
    _, records = dict_rows(read_tabular(filename, data))
    imported = 0
    skipped = 0
    auto_skus = 0
    stamp = now_iso()
    with db_connect() as conn:
        for record in records:
            week = normalize_week_label(record_value(record, "Week", "周次"))
            site = clean_text(record_value(record, "Site", "国家"))
            sku = clean_text(record_value(record, "SKU", "item_sku_id"))
            name = clean_text(record_value(record, "Product name", "SKU名称", "商品名称"))
            brand = clean_text(record_value(record, "Brand", "品牌"))
            ean = clean_text(record_value(record, "EAN"))
            po = clean_text(record_value(record, "PO#", "PO", "采购单号"))
            received_raw = record_value(
                record, "Actual Recieve Quantity", "Actual Receive Quantity", "实际入库数量")
            adjustment_raw = record_value(record, "Adjustment quantity", "调整数量")
            if not week or not site or not sku:
                skipped += 1
                continue
            received = num(received_raw) + num(adjustment_raw)
            conn.execute(
                """INSERT INTO reporting_inbound(
                     week_label, po_number, site, sku, received_qty, source_file, updated_at)
                   VALUES (?, ?, ?, ?, ?, ?, ?)
                   ON CONFLICT(week_label, po_number, site, sku) DO UPDATE SET
                     received_qty=excluded.received_qty,
                     source_file=excluded.source_file,
                     updated_at=excluded.updated_at""",
                (week, po, site, sku, received, filename, stamp),
            )
            before = conn.execute(
                "SELECT active FROM reporting_skus WHERE site=? AND sku=?",
                (site, sku),
            ).fetchone()
            conn.execute(
                """INSERT INTO reporting_skus(
                     site, sku, ean, sku_name, brand,
                     baseline_sales_delta, baseline_inventory_delta,
                     active, created_at, updated_at)
                   VALUES (?, ?, ?, ?, ?, 0, 0, 1, ?, ?)
                   ON CONFLICT(site, sku) DO UPDATE SET
                     ean=COALESCE(NULLIF(excluded.ean, ''), reporting_skus.ean),
                     sku_name=COALESCE(NULLIF(excluded.sku_name, ''), reporting_skus.sku_name),
                     brand=COALESCE(NULLIF(excluded.brand, ''), reporting_skus.brand),
                     active=1,
                     updated_at=excluded.updated_at""",
                (site, sku, ean, name, brand, stamp, stamp),
            )
            if before is None:
                auto_skus += 1
            imported += 1
        add_log(conn, "reporting_inbound", filename, imported, skipped,
                f"相同周次、PO、国家和SKU已覆盖；新增报数SKU {auto_skus} 个")
    return {"imported": imported, "skipped": skipped, "message": "周度入库已导入"}


def canonical_base_rows(conn, site=None, erp=None):
    site = clean_text(site)
    erp = clean_text(erp).casefold()
    site_records = []
    for record in conn.execute("SELECT * FROM base_rows"):
        row = dict(record)
        if site and clean_text(row.get("site")) != site:
            continue
        site_records.append(row)
    eligible_keys = {
        (row["site"], row["item_sku_id"])
        for row in site_records
        if not erp or erp in {
            clean_text(row.get("purchaser_erp_acct")).casefold(),
            clean_text(row.get("saler_erp_acct")).casefold(),
        }
    }
    records = [
        row for row in site_records
        if (row["site"], row["item_sku_id"]) in eligible_keys
    ]
    groups = {}
    for row in records:
        groups.setdefault((row["site"], row["item_sku_id"]), []).append(row)
    result = []
    for _, rows in groups.items():
        summary = next(
            (row for row in rows if clean_text(row["warehouse_id"]).upper() == clean_text(row["site"]).upper()),
            None,
        )
        if summary:
            result.append(summary)
            continue
        if len(rows) == 1:
            result.append(rows[0])
            continue
        chosen = max(rows, key=lambda row: (num(row["canuse_qtty"]), num(row["stock_qtty"])))
        combined = dict(chosen)
        for field in ("canuse_qtty", "stock_qtty", "intransit_qtty"):
            combined[field] = sum(num(row[field]) for row in rows)
        result.append(combined)
    return result


def all_context(conn):
    direct = {row["brand_key"]: dict(row) for row in conn.execute("SELECT * FROM direct_rules")}
    quotes = {}
    for row in conn.execute("SELECT * FROM supplier_quotes ORDER BY net_price"):
        quotes.setdefault(row["normalized_ean"], []).append(dict(row))
    soa = {}
    for row in conn.execute("SELECT * FROM soa_rules"):
        item = dict(row)
        sku = clean_text(item.get("sku"))
        if sku:
            soa.setdefault(f"sku:{sku}", []).append(item)
        ean = normalize_ean(item.get("normalized_ean") or item.get("original_ean"))
        if ean:
            soa.setdefault(f"ean:{ean}", []).append(item)
    return direct, quotes, soa


def rule_for(row, direct):
    brand = clean_text(row.get("brandname_en") or row.get("brandname_cn"))
    return direct.get(brand.casefold(), {
        "brand": brand, "is_direct": 0, "designated_supplier": "", "has_soa": 0
    })


def active_soa_for(row, soa, on_date=None):
    on_date = on_date or date.today().isoformat()
    candidates = soa_candidates_for(row, soa)
    valid = [
        item for item in candidates
        if (not item["start_date"] or item["start_date"] <= on_date)
        and (not item["end_date"] or item["end_date"] >= on_date)
    ]
    return max(valid, key=lambda item: num(item["soa_amount"]), default=None)


def soa_candidates_for(row, soa):
    keys = [f"sku:{clean_text(row.get('item_sku_id'))}"]
    keys.extend(f"ean:{ean}" for ean in extract_eans(row.get("upc"), row.get("barcode")))
    seen = set()
    result = []
    for key in keys:
        for item in soa.get(key, []):
            identity = (
                item.get("id"), item.get("sku"), item.get("normalized_ean"),
                item.get("start_date"), item.get("end_date"), item.get("soa_amount"), item.get("msrp"),
            )
            if identity in seen:
                continue
            seen.add(identity)
            result.append(item)
    return result


def recent_margin(row, settings):
    for days in (7, 14, 30):
        sales = num(row.get(f"sale_qtty_{days}days"))
        valid_days = num(row.get(f"onshelf_instock_days_in{days}days"))
        margin = row.get(f"mdse_margin_{days}days")
        if margin is not None and sales >= settings["min_effective_sales"] and valid_days >= settings["min_effective_days"]:
            return float(margin), days
    return None, None


def interval_rate(row, sales_end, sales_start, days_end, days_start):
    quantity = max(0.0, num(row.get(sales_end)) - num(row.get(sales_start)))
    valid_days = max(0.0, num(row.get(days_end)) - num(row.get(days_start)))
    return quantity / valid_days if valid_days > 0 else None


def forecast(row, settings):
    rates = [
        (
            num(row.get("sale_qtty_7days")) / num(row.get("onshelf_instock_days_in7days"))
            if num(row.get("onshelf_instock_days_in7days")) > 0 else None,
            settings["forecast_weight_7"],
            "近7天",
        ),
        (
            interval_rate(row, "sale_qtty_14days", "sale_qtty_7days",
                          "onshelf_instock_days_in14days", "onshelf_instock_days_in7days"),
            settings["forecast_weight_8_14"],
            "第8-14天",
        ),
        (
            interval_rate(row, "sale_qtty_30days", "sale_qtty_14days",
                          "onshelf_instock_days_in30days", "onshelf_instock_days_in14days"),
            settings["forecast_weight_15_30"],
            "第15-30天",
        ),
    ]
    usable = [(rate, weight, label) for rate, weight, label in rates if rate is not None]
    total_valid_days = num(row.get("onshelf_instock_days_in30days"))
    total_sales = num(row.get("sale_qtty_30days"))
    if not usable or total_valid_days <= 0 or total_sales <= 0:
        return None, "缺少有效历史销量"
    weight_sum = sum(weight for _, weight, _ in usable)
    daily = sum(rate * weight for rate, weight, _ in usable) / weight_sum
    baseline = total_sales / total_valid_days
    daily = min(max(daily, baseline * settings["forecast_floor_ratio"]),
                baseline * settings["forecast_cap_ratio"])
    units = math.ceil(daily * settings["forecast_days"])
    details = " + ".join(f"{label} {rate:.2f}/天" for rate, _, label in usable)
    return {"daily": daily, "units": units, "details": details}, ""


def hero_sku_map(base_rows, settings):
    metrics = []
    for row in base_rows:
        fcst, _ = forecast(row, settings)
        current_price = num(row.get("promotion_price")) or num(row.get("jd_price"))
        inventory_value = (
            num(row.get("canuse_qtty")) + num(row.get("intransit_qtty"))
        ) * num(row.get("org_inventory_unit_price"))
        fcst_sales_value = (fcst["units"] * current_price) if fcst else 0
        metrics.append({
            "key": (row["site"], row["item_sku_id"]),
            "inventory_value": inventory_value,
            "fcst_sales_value": fcst_sales_value,
        })

    def ranked(field, percentage):
        limit = math.ceil(len(metrics) * max(0, min(1, num(percentage))))
        eligible = sorted(
            (item for item in metrics if item[field] > 0),
            key=lambda item: item[field],
            reverse=True,
        )
        return {
            item["key"]: rank
            for rank, item in enumerate(eligible[:limit], 1)
        }

    inventory_ranks = ranked(
        "inventory_value", settings["hero_inventory_top_percent"]
    )
    sales_ranks = ranked(
        "fcst_sales_value", settings["hero_fcst_sales_top_percent"]
    )
    result = {}
    for item in metrics:
        key = item["key"]
        reasons = []
        if key in inventory_ranks:
            reasons.append("inventory")
        if key in sales_ranks:
            reasons.append("fcst_sales")
        result[key] = {
            "is_hero": bool(reasons),
            "hero_reasons": reasons,
            "hero_inventory_rank": inventory_ranks.get(key),
            "hero_fcst_sales_rank": sales_ranks.get(key),
            "hero_inventory_value": item["inventory_value"],
            "hero_fcst_sales_value": item["fcst_sales_value"],
        }
    return result


def gross_margin(sell_gross, cost_net, soa_amount, vat_rate):
    sell_net = sell_gross / (1 + vat_rate) if sell_gross > 0 else 0
    effective_cost = max(0.0, cost_net - soa_amount)
    return (sell_net - effective_cost) / sell_net if sell_net > 0 else None


def quote_gross_price(cost_net, vat_rate):
    return round(cost_net * (1 + vat_rate), 2) if cost_net is not None else None


def supplier_margin_threshold(row, rule, settings):
    if clean_text(row.get("brandname_en")).casefold() == "apple":
        return settings["apple_quote_margin_min"]
    if rule.get("is_direct"):
        return None
    return settings["nondirect_margin_floor"]


def matched_quotes(row, quotes):
    result = {}
    for ean in extract_eans(row.get("upc"), row.get("barcode")):
        for quote in quotes.get(ean, []):
            current = result.get(quote["supplier"])
            if current is None or quote["net_price"] < current["net_price"]:
                result[quote["supplier"]] = dict(quote, matched_ean=ean)
    return sorted(result.values(), key=lambda item: item["net_price"])


def supplier_rankings(row, rule, quotes, soa_item, settings):
    sell_price = num(row.get("promotion_price")) or num(row.get("jd_price"))
    soa_amount = num(soa_item["soa_amount"]) if soa_item else 0
    threshold = supplier_margin_threshold(row, rule, settings)
    designated = normalize_supplier_name(rule.get("designated_supplier"))
    matched = matched_quotes(row, quotes)
    ranked = []
    for quote in matched:
        quote_supplier = normalize_supplier_name(quote["supplier"])
        if rule.get("is_direct") and designated:
            if designated not in quote_supplier and quote_supplier not in designated:
                continue
        margin = gross_margin(sell_price, quote["net_price"], soa_amount, settings["vat_rate"])
        quote["gross_price"] = quote_gross_price(quote["net_price"], settings["vat_rate"])
        quote["projected_margin"] = margin
        quote["qualified"] = True if threshold is None else (margin is not None and margin >= threshold)
        ranked.append(quote)
    if not matched:
        return None, [], "no_quote"
    if not ranked:
        return None, [], "designated_quote_unqualified" if rule.get("is_direct") and designated else "no_quote"
    if ranked[0]["qualified"]:
        return ranked[0], ranked[:3], ""
    if rule.get("is_direct") and designated:
        return None, ranked[:3], "designated_quote_unqualified"
    return None, ranked[:3], "quote_margin_unqualified"


def replenishment_rows(conn, site=None, erp=None):
    settings = settings_dict(conn)
    direct, quotes, soa = all_context(conn)
    base_rows = canonical_base_rows(conn, site, erp)
    hero_map = hero_sku_map(base_rows, settings)
    result = []
    for row in base_rows:
        rule = rule_for(row, direct)
        fcst, forecast_warning = forecast(row, settings)
        margin, margin_days = recent_margin(row, settings)
        current_price = num(row.get("promotion_price")) or num(row.get("jd_price"))
        same_price = current_price > 0 and math.isclose(num(row.get("promotion_price")), num(row.get("jd_price")))
        risk_codes = []
        if forecast_warning:
            risk_codes.append("missing_sales")
        if same_price:
            risk_codes.append("price_equals_jd")
        soa_item = active_soa_for(row, soa)
        supplier, quote_rankings, supplier_risk = supplier_rankings(row, rule, quotes, soa_item, settings)
        canuse = num(row.get("canuse_qtty"))
        intransit = num(row.get("intransit_qtty"))
        suggested = max(0, math.ceil(fcst["units"] - canuse - intransit)) if fcst else 0
        suggested_unit_cost = (
            supplier["net_price"] if supplier
            else (
                quote_rankings[0]["net_price"]
                if quote_rankings else num(row.get("org_inventory_unit_price"))
            )
        )
        suggested_amount = suggested * suggested_unit_cost
        warehouse_quote_net = nullable_num(row.get("org_inventory_unit_price"))
        warehouse_quote_gross = (
            nullable_num(row.get("org_inventory_unit_price_vat"))
            or (quote_gross_price(warehouse_quote_net, settings["vat_rate"]) if warehouse_quote_net is not None else None)
        )
        warehouse_quote_net = round(warehouse_quote_net, 2) if warehouse_quote_net is not None else None
        warehouse_quote_gross = round(warehouse_quote_gross, 2) if warehouse_quote_gross is not None else None
        if suggested > 0 and supplier_risk:
            risk_codes.append(supplier_risk)
        result.append({
            "site": row["site"],
            "erp": erp,
            "sku": row["item_sku_id"],
            "name": row["item_sku_name"],
            "brand": row["brandname_en"] or row["brandname_cn"],
            "status": row["sku_status_name"] or row["sku_status_cd"],
            "eans": ", ".join(extract_eans(row.get("upc"), row.get("barcode"))),
            "current_price": current_price,
            "warehouse_quote_net": warehouse_quote_net,
            "warehouse_quote_gross": warehouse_quote_gross,
            "recent_margin": margin,
            "margin_period": margin_days,
            "forecast_daily": fcst["daily"] if fcst else None,
            "forecast_units": fcst["units"] if fcst else None,
            "forecast_detail": fcst["details"] if fcst else "",
            "canuse": canuse,
            "intransit": intransit,
            "suggested_qty": suggested,
            "suggested_unit_cost": suggested_unit_cost,
            "suggested_amount": suggested_amount,
            "supplier": supplier["supplier"] if supplier else "",
            "supplier_price": supplier["net_price"] if supplier else None,
            "supplier_price_gross": supplier["gross_price"] if supplier else None,
            "supplier_margin": supplier["projected_margin"] if supplier else None,
            "quote_rankings": [
                {
                    "rank": index + 1,
                    "supplier": quote["supplier"],
                    "price": quote["net_price"],
                    "price_gross": quote["gross_price"],
                    "margin": quote["projected_margin"],
                    "qualified": quote["qualified"],
                }
                for index, quote in enumerate(quote_rankings)
            ],
            "is_direct": bool(rule.get("is_direct")),
            "soa_amount": num(soa_item["soa_amount"]) if soa_item else 0,
            "risk_codes": list(dict.fromkeys(risk_codes)),
            "needs_sourcing": suggested > 0 and supplier is None,
            "needs_replenishment": suggested > 0,
            **hero_map[(row["site"], row["item_sku_id"])],
        })
    return result


def apple_master_lookup(conn):
    rows = [dict(row) for row in conn.execute("SELECT * FROM apple_product_master")]
    by_sku = {clean_text(row["sku"]): row for row in rows if clean_text(row.get("sku"))}
    by_ean = {}
    for row in rows:
        ean = normalize_ean(row.get("normalized_ean") or row.get("original_ean"))
        if ean and ean not in by_ean:
            by_ean[ean] = row
    return rows, by_sku, by_ean


def apple_master_for_row(row, by_sku):
    sku = clean_text(row.get("sku") or row.get("item_sku_id"))
    return by_sku.get(sku)


def parse_apple_storage(*values):
    text = " ".join(clean_text(value) for value in values)
    prioritized = re.search(r"(\d+(?:\.\d+)?)\s*(TB|GB)\s*(?:SSD|storage)", text, re.I)
    matches = [prioritized] if prioritized else list(re.finditer(r"(\d+(?:\.\d+)?)\s*(TB|GB)", text, re.I))
    if not matches:
        return "", None
    candidates = []
    for match in matches:
        amount = float(match.group(1))
        unit = match.group(2).upper()
        gb = amount * 1024 if unit == "TB" else amount
        label_amount = int(amount) if amount.is_integer() else amount
        candidates.append((gb, f"{label_amount:g}{unit}"))
    gb, label = max(candidates, key=lambda item: item[0])
    return label, gb


def quote_history_for_eans(conn, eans):
    eans = sorted({ean for ean in eans if ean})
    if not eans:
        return {}
    placeholders = ",".join("?" for _ in eans)
    history = {}
    for row in conn.execute(
        f"""SELECT normalized_ean, supplier, net_price, observed_at, source_file
            FROM supplier_quote_history
            WHERE normalized_ean IN ({placeholders})
            ORDER BY normalized_ean, supplier, observed_at DESC, id DESC""",
        eans,
    ):
        history.setdefault(row["normalized_ean"], {}).setdefault(row["supplier"], []).append(dict(row))
    return history


def quote_trend_for_row(eans, history):
    supplier_items = {}
    for ean in eans:
        for supplier, observations in history.get(ean, {}).items():
            if not observations:
                continue
            latest = observations[0]
            previous = next(
                (
                    item for item in observations[1:]
                    if item["observed_at"] != latest["observed_at"]
                    or num(item["net_price"]) != num(latest["net_price"])
                ),
                None,
            )
            current = supplier_items.get(supplier)
            if current is None or num(latest["net_price"]) < num(current["latest_price"]):
                supplier_items[supplier] = {
                    "supplier": supplier,
                    "latest_price": num(latest["net_price"]),
                    "latest_at": latest["observed_at"],
                    "previous_price": num(previous["net_price"]) if previous else None,
                    "previous_at": previous["observed_at"] if previous else None,
                    "source_file": latest["source_file"],
                }
    items = list(supplier_items.values())
    for item in items:
        previous = item.get("previous_price")
        if previous:
            item["delta"] = item["latest_price"] - previous
            item["delta_pct"] = item["delta"] / previous
        else:
            item["delta"] = None
            item["delta_pct"] = None
    items.sort(key=lambda item: item["latest_price"])
    latest_market = items[0]["latest_price"] if items else None
    previous_candidates = [item["previous_price"] for item in items if item.get("previous_price") is not None]
    previous_market = min(previous_candidates) if previous_candidates else None
    market_delta = latest_market - previous_market if latest_market is not None and previous_market else None
    market_delta_pct = market_delta / previous_market if market_delta is not None and previous_market else None
    return {
        "latest_market_price": latest_market,
        "previous_market_price": previous_market,
        "market_delta": market_delta,
        "market_delta_pct": market_delta_pct,
        "last_quote_update": max((item["latest_at"] for item in items), default=""),
        "trend_suppliers": items[:5],
    }


def apple_focus_rows(conn, site=None, erp=None):
    _, by_sku, _ = apple_master_lookup(conn)
    replenishment = replenishment_rows(conn, site, erp)
    apple_rows = []
    all_eans = set()
    for row in replenishment:
        master = apple_master_for_row(row, by_sku)
        if not master:
            continue
        eans = extract_eans(row.get("eans"), master.get("original_ean"))
        all_eans.update(eans)
        description = clean_text(master.get("description"))
        marketing_flag = clean_text(master.get("marketing_flag"))
        storage_label, storage_sort = parse_apple_storage(description, row.get("name"), marketing_flag)
        item = dict(row)
        item["master_brand"] = clean_text(master.get("brand")) or "Apple"
        item["apple_model"] = clean_text(master.get("model"))
        item["apple_series"] = item["apple_model"] or item["master_brand"]
        item["marketing_flag"] = marketing_flag
        item["apple_variant"] = marketing_flag or item["apple_model"] or clean_text(row.get("name"))
        item["npi"] = clean_text(master.get("npi"))
        item["part_number"] = clean_text(master.get("part_number"))
        item["apple_description"] = description
        item["storage_label"] = storage_label
        item["storage_sort"] = storage_sort
        item["apple_master_matched"] = True
        item["_apple_eans"] = eans
        apple_rows.append(item)
    history = quote_history_for_eans(conn, all_eans)
    for row in apple_rows:
        trend = quote_trend_for_row(row.pop("_apple_eans", []), history)
        row.update(trend)
    apple_rows.sort(key=lambda row: (
        clean_text(row.get("apple_series")).casefold(),
        clean_text(row.get("apple_variant")).casefold(),
        num(row.get("storage_sort")),
        clean_text(row.get("name")).casefold(),
    ))
    return apple_rows


def filter_apple_focus_rows(rows, query):
    search = clean_text(query.get("search", [""])[0]).casefold()
    brand_filter = clean_text(query.get("brand", [""])[0]).casefold()
    model_filter = clean_text(query.get("model", [""])[0]).casefold()
    flag_filter = clean_text(query.get("marketing_flag", [""])[0]).casefold()
    npi_filter = clean_text(query.get("npi", [""])[0]).casefold()
    supplier_filter = clean_text(query.get("supplier", [""])[0]).casefold()
    needed_only = query.get("needed_only", ["0"])[0] == "1"
    output = []
    for row in rows:
        haystack = " ".join(clean_text(row.get(key)) for key in (
            "sku", "name", "brand", "master_brand", "eans", "supplier", "apple_model",
            "marketing_flag", "npi", "part_number", "apple_description",
        )).casefold()
        if search and search not in haystack:
            continue
        if brand_filter and clean_text(row.get("master_brand")).casefold() != brand_filter:
            continue
        if model_filter and clean_text(row.get("apple_model")).casefold() != model_filter:
            continue
        if flag_filter and clean_text(row.get("marketing_flag")).casefold() != flag_filter:
            continue
        if npi_filter and clean_text(row.get("npi")).casefold() != npi_filter:
            continue
        if supplier_filter and clean_text(row.get("supplier")).casefold() != supplier_filter:
            continue
        if needed_only and not row.get("needs_replenishment"):
            continue
        output.append(row)
    output.sort(key=lambda row: num(row.get("suggested_amount")), reverse=True)
    return output


def annotate_apple_focus_metrics(rows):
    total_fcst_units = sum(num(row.get("forecast_units")) for row in rows)
    for row in rows:
        forecast_daily = num(row.get("forecast_daily"))
        canuse = num(row.get("canuse"))
        intransit = num(row.get("intransit"))
        row["available_turnover_days"] = canuse / forecast_daily if forecast_daily > 0 else None
        row["total_turnover_days"] = (canuse + intransit) / forecast_daily if forecast_daily > 0 else None
        row["fcst_mix"] = num(row.get("forecast_units")) / total_fcst_units if total_fcst_units > 0 else None
    return rows


def apple_export_groups(rows):
    total_fcst_units = sum(num(row.get("forecast_units")) for row in rows)
    groups = {}
    for row in rows:
        brand = clean_text(row.get("master_brand")) or clean_text(row.get("brand")) or "Brand"
        series_name = clean_text(row.get("apple_series")) or clean_text(row.get("apple_model")) or "Unassigned"
        key = (brand.casefold(), series_name.casefold())
        group = groups.setdefault(key, {
            "brand": brand,
            "series_name": series_name,
            "series": f"{brand} / {series_name}",
            "rows": [],
            "canuse": 0,
            "intransit": 0,
            "forecast_daily": 0,
            "forecast_units": 0,
            "suggested_qty": 0,
            "suggested_amount": 0,
            "latest_market_price": None,
        })
        group["rows"].append(row)
        group["canuse"] += num(row.get("canuse"))
        group["intransit"] += num(row.get("intransit"))
        group["forecast_daily"] += num(row.get("forecast_daily"))
        group["forecast_units"] += num(row.get("forecast_units"))
        group["suggested_qty"] += num(row.get("suggested_qty"))
        group["suggested_amount"] += num(row.get("suggested_amount"))
        latest_market = row.get("latest_market_price")
        if latest_market is not None:
            latest_market = num(latest_market)
            group["latest_market_price"] = (
                latest_market if group["latest_market_price"] is None
                else min(group["latest_market_price"], latest_market)
            )
    for group in groups.values():
        forecast_daily = num(group.get("forecast_daily"))
        canuse = num(group.get("canuse"))
        intransit = num(group.get("intransit"))
        group["available_turnover_days"] = canuse / forecast_daily if forecast_daily > 0 else None
        group["total_turnover_days"] = (canuse + intransit) / forecast_daily if forecast_daily > 0 else None
        group["fcst_mix"] = num(group.get("forecast_units")) / total_fcst_units if total_fcst_units > 0 else None
    group_list = list(groups.values())
    for group in group_list:
        group["rows"].sort(key=lambda row: (
            clean_text(row.get("apple_variant")).casefold(),
            num(row.get("storage_sort"), 999999),
            clean_text(row.get("name")).casefold(),
        ))
    return sorted(
        group_list,
        key=lambda group: (-num(group.get("suggested_amount")), clean_text(group.get("series")).casefold()),
    )


def xlsx_escaped(value):
    return (
        safe_xml_text(value)
        .replace("&", "&amp;")
        .replace("<", "&lt;")
        .replace(">", "&gt;")
        .replace('"', "&quot;")
    )


def xlsx_cell_with_style(row_index, column_index, value, style_id=0):
    reference = f"{excel_column_name(column_index)}{row_index}"
    style = f' s="{style_id}"' if style_id else ""
    if value is None or value == "":
        return f'<c r="{reference}"{style}/>'
    if isinstance(value, (int, float)) and not isinstance(value, bool):
        return f'<c r="{reference}"{style}><v>{value:g}</v></c>'
    escaped = xlsx_escaped(value)
    return (
        f'<c r="{reference}" t="inlineStr"{style}>'
        f'<is><t xml:space="preserve">{escaped}</t></is></c>'
    )


def apple_focus_xlsx(rows, lang="zh"):
    headers_zh = [
        "行类型", "品牌", "产品系列", "SKU", "SKU名称", "型号", "子系列/Marketing Flag",
        "NPI", "Part Number", "EAN", "容量", "FCST数量", "FCST日销",
        "当前价", "仓报价未税", "仓报价含税", "可用库存", "在途",
        "可用周转天数", "含在途周转天数", "FCST Mix",
        "建议补货", "建议补货金额",
        "建议供应商", "供应商未税价", "供应商含税价", "供应商毛利率",
        "最新市场价", "上次市场价", "市场价变化", "市场价变化率", "风险",
    ]
    headers_en = [
        "Row Type", "Brand", "Product Series", "SKU", "SKU Name", "Model", "Variant / Marketing Flag",
        "NPI", "Part Number", "EAN", "Capacity", "FCST Units", "FCST Daily",
        "Current Price", "Warehouse Net Quote", "Warehouse Gross Quote",
        "Available", "In Transit", "Available Turnover Days", "Turnover Days incl. In-Transit",
        "FCST Mix", "Suggested Qty", "Suggested Amount",
        "Recommended Supplier", "Supplier Net Price", "Supplier Gross Price", "Supplier Margin",
        "Latest Market Price", "Previous Market Price", "Market Change", "Market Change %", "Risk",
    ]
    headers = headers_en if lang == "en" else headers_zh
    summary_label = "Series Summary" if lang == "en" else "系列汇总"
    detail_label = "SKU Detail" if lang == "en" else "SKU明细"
    output_rows = []
    for group_index, group in enumerate(apple_export_groups(rows)):
        output_rows.append({
            "series_index": group_index,
            "summary": True,
            "values": [
                summary_label, group["brand"], group["series_name"], "", "", "", "", "", "", "", "",
                "", "", "", "", "", group["canuse"], group["intransit"], group["available_turnover_days"],
                group["total_turnover_days"], group["fcst_mix"], group["suggested_qty"],
                group["suggested_amount"], "", "", "", "", group["latest_market_price"],
                "", "", "", "",
            ],
        })
        for row in group["rows"]:
            output_rows.append({
                "series_index": group_index,
                "summary": False,
                "values": [
                    detail_label,
                    row.get("master_brand"),
                    row.get("apple_series"),
                    row.get("sku"),
                    row.get("name"),
                    row.get("apple_model"),
                    row.get("apple_variant"),
                    row.get("npi"),
                    row.get("part_number"),
                    row.get("eans"),
                    row.get("storage_label"),
                    row.get("forecast_units"),
                    row.get("forecast_daily"),
                    row.get("current_price"),
                    row.get("warehouse_quote_net"),
                    row.get("warehouse_quote_gross"),
                    row.get("canuse"),
                    row.get("intransit"),
                    row.get("available_turnover_days"),
                    row.get("total_turnover_days"),
                    row.get("fcst_mix"),
                    row.get("suggested_qty"),
                    row.get("suggested_amount"),
                    row.get("supplier"),
                    row.get("supplier_price"),
                    row.get("supplier_price_gross"),
                    row.get("supplier_margin"),
                    row.get("latest_market_price"),
                    row.get("previous_market_price"),
                    row.get("market_delta"),
                    row.get("market_delta_pct"),
                    row.get("risk"),
                ],
            })
    palette = ["FFEAF4FF", "FFEAF8EE", "FFFFF4E5", "FFF3EEFF", "FFFFECEC", "FFEFFFFB", "FFF7F7E8", "FFEFF2F7"]
    row_xml = []
    header_cells = "".join(
        xlsx_cell_with_style(1, column_index, value, 1)
        for column_index, value in enumerate(headers, 1)
    )
    row_xml.append(f'<row r="1">{header_cells}</row>')
    for row_index, row in enumerate(output_rows, 2):
        color_index = row["series_index"] % len(palette)
        style_id = 3 + color_index * 2 + (0 if row["summary"] else 1)
        cells = "".join(
            xlsx_cell_with_style(row_index, column_index, value, style_id)
            for column_index, value in enumerate(row["values"], 1)
        )
        row_xml.append(f'<row r="{row_index}">{cells}</row>')
    last_column = excel_column_name(len(headers))
    widths = [
        '<col min="1" max="1" width="16" customWidth="1"/>',
        '<col min="2" max="2" width="18" customWidth="1"/>',
        '<col min="3" max="3" width="14" customWidth="1"/>',
        '<col min="4" max="4" width="36" customWidth="1"/>',
        '<col min="5" max="10" width="18" customWidth="1"/>',
        '<col min="11" max="25" width="16" customWidth="1"/>',
        '<col min="26" max="26" width="36" customWidth="1"/>',
    ]
    sheet = f"""<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<worksheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main">
  <dimension ref="A1:{last_column}{len(output_rows) + 1}"/>
  <sheetViews><sheetView workbookViewId="0"><pane ySplit="1" topLeftCell="A2" activePane="bottomLeft" state="frozen"/></sheetView></sheetViews>
  <cols>{''.join(widths)}</cols>
  <sheetData>{''.join(row_xml)}</sheetData>
  <autoFilter ref="A1:{last_column}{len(output_rows) + 1}"/>
</worksheet>"""
    fills = [
        '<fill><patternFill patternType="none"/></fill>',
        '<fill><patternFill patternType="gray125"/></fill>',
        '<fill><patternFill patternType="solid"><fgColor rgb="FF1F4E78"/><bgColor indexed="64"/></patternFill></fill>',
    ]
    for color in palette:
        fills.append(f'<fill><patternFill patternType="solid"><fgColor rgb="{color}"/><bgColor indexed="64"/></patternFill></fill>')
    cell_xfs = [
        '<xf numFmtId="0" fontId="0" fillId="0" borderId="0" xfId="0"/>',
        '<xf numFmtId="0" fontId="1" fillId="2" borderId="1" xfId="0" applyFont="1" applyFill="1" applyAlignment="1" applyBorder="1"><alignment horizontal="center"/></xf>',
        '<xf numFmtId="0" fontId="0" fillId="0" borderId="1" xfId="0" applyBorder="1"/>',
    ]
    for index, _ in enumerate(palette):
        fill_id = 3 + index
        cell_xfs.append(
            f'<xf numFmtId="0" fontId="2" fillId="{fill_id}" borderId="1" xfId="0" applyFont="1" applyFill="1" applyBorder="1"/>'
        )
        cell_xfs.append(
            f'<xf numFmtId="0" fontId="0" fillId="{fill_id}" borderId="1" xfId="0" applyFill="1" applyBorder="1"/>'
        )
    styles = f"""<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<styleSheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main">
  <fonts count="3"><font><sz val="11"/><name val="Aptos"/></font><font><b/><color rgb="FFFFFFFF"/><sz val="11"/><name val="Aptos"/></font><font><b/><sz val="11"/><name val="Aptos"/></font></fonts>
  <fills count="{len(fills)}">{''.join(fills)}</fills>
  <borders count="2"><border><left/><right/><top/><bottom/><diagonal/></border><border><left style="thin"><color rgb="FFD9E0E6"/></left><right style="thin"><color rgb="FFD9E0E6"/></right><top style="thin"><color rgb="FFD9E0E6"/></top><bottom style="thin"><color rgb="FFD9E0E6"/></bottom><diagonal/></border></borders>
  <cellStyleXfs count="1"><xf numFmtId="0" fontId="0" fillId="0" borderId="0"/></cellStyleXfs>
  <cellXfs count="{len(cell_xfs)}">{''.join(cell_xfs)}</cellXfs>
  <cellStyles count="1"><cellStyle name="Normal" xfId="0" builtinId="0"/></cellStyles>
</styleSheet>"""
    output = io.BytesIO()
    with zipfile.ZipFile(output, "w", zipfile.ZIP_DEFLATED) as archive:
        archive.writestr("[Content_Types].xml", """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types"><Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/><Default Extension="xml" ContentType="application/xml"/><Override PartName="/xl/workbook.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet.main+xml"/><Override PartName="/xl/worksheets/sheet1.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.worksheet+xml"/><Override PartName="/xl/styles.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.styles+xml"/></Types>""")
        archive.writestr("_rels/.rels", """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="xl/workbook.xml"/></Relationships>""")
        archive.writestr("xl/workbook.xml", """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<workbook xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main" xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships"><sheets><sheet name="Apple Focus" sheetId="1" r:id="rId1"/></sheets></workbook>""")
        archive.writestr("xl/_rels/workbook.xml.rels", """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/worksheet" Target="worksheets/sheet1.xml"/><Relationship Id="rId2" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/styles" Target="styles.xml"/></Relationships>""")
        archive.writestr("xl/worksheets/sheet1.xml", sheet)
        archive.writestr("xl/styles.xml", styles)
    return output.getvalue()


def weighted_history_price(row, settings):
    intervals = []
    periods = [
        ("gmv_7days", None, "sale_qtty_7days", None, settings["forecast_weight_7"]),
        ("gmv_14days", "gmv_7days", "sale_qtty_14days", "sale_qtty_7days",
         settings["forecast_weight_8_14"]),
        ("gmv_30days", "gmv_14days", "sale_qtty_30days", "sale_qtty_14days",
         settings["forecast_weight_15_30"]),
    ]
    for gmv_end, gmv_start, sales_end, sales_start, weight in periods:
        gmv = num(row.get(gmv_end)) - (num(row.get(gmv_start)) if gmv_start else 0)
        sales = num(row.get(sales_end)) - (num(row.get(sales_start)) if sales_start else 0)
        if gmv > 0 and sales > 0:
            intervals.append((gmv / sales, weight))
    if not intervals:
        return None
    total_weight = sum(weight for _, weight in intervals)
    return sum(price * weight for price, weight in intervals) / total_weight


def round_price(value, rule):
    if value is None:
        return None
    if rule == "整数":
        return float(math.ceil(value))
    if rule == "0.90":
        return math.floor(value) + 0.90 if value <= math.floor(value) + 0.90 else math.floor(value) + 1.90
    return math.floor(value) + 0.99 if value <= math.floor(value) + 0.99 else math.floor(value) + 1.99


def soa_event_key(brand, start_date, end_date):
    return "|".join([clean_text(brand), clean_text(start_date), clean_text(end_date)])


def iso_week_label(start_date, end_date):
    try:
        start = date.fromisoformat(normalize_date(start_date))
        end = date.fromisoformat(normalize_date(end_date))
    except ValueError:
        labels = []
        for value in (start_date, end_date):
            try:
                iso = date.fromisoformat(normalize_date(value)).isocalendar()
                labels.append(f"{iso.year}-W{iso.week:02d}")
            except ValueError:
                pass
        if not labels:
            return "—"
        return labels[0] if len(set(labels)) == 1 else f"{labels[0]} - {labels[-1]}"
    if end < start:
        start, end = end, start
    labels = []
    cursor = start
    while cursor <= end:
        iso = cursor.isocalendar()
        label = f"{iso.year}-W{iso.week:02d}"
        if not labels or labels[-1] != label:
            labels.append(label)
        cursor += timedelta(days=1)
    if not labels:
        return "—"
    return labels[0] if len(set(labels)) == 1 else f"{labels[0]} - {labels[-1]}"


def promotion_calendar_payload(conn, query):
    grouped = {}
    for row in conn.execute(
        """SELECT brand, start_date, end_date, sku, normalized_ean, msrp
           FROM soa_rules
           WHERE msrp IS NOT NULL
           ORDER BY start_date, end_date, brand"""
    ):
        brand = clean_text(row["brand"]) or "Unknown"
        start = clean_text(row["start_date"])
        end = clean_text(row["end_date"])
        key = soa_event_key(brand, start, end)
        item = grouped.setdefault(key, {
            "key": key,
            "brand": brand,
            "start_date": start,
            "end_date": end,
            "week_label": iso_week_label(start, end),
            "item_set": set(),
            "msrp_min": None,
            "msrp_max": None,
        })
        sku = clean_text(row["sku"])
        if sku:
            item["item_set"].add(f"sku:{sku}")
        ean = normalize_ean(row["normalized_ean"])
        if ean:
            item["item_set"].add(f"ean:{ean}")
        msrp = num(row["msrp"], None)
        if msrp is not None:
            item["msrp_min"] = msrp if item["msrp_min"] is None else min(item["msrp_min"], msrp)
            item["msrp_max"] = msrp if item["msrp_max"] is None else max(item["msrp_max"], msrp)
    events = []
    for item in grouped.values():
        events.append({
            "key": item["key"],
            "brand": item["brand"],
            "start_date": item["start_date"],
            "end_date": item["end_date"],
            "week_label": item["week_label"],
            "sku_count": len(item["item_set"]),
            "msrp_min": item["msrp_min"],
            "msrp_max": item["msrp_max"],
        })
    def calendar_sort_key(item):
        start = normalize_date(item.get("start_date"))
        end = normalize_date(item.get("end_date"))
        if not re.match(r"\d{4}-\d{2}-\d{2}$", start):
            start = "9999-12-31"
        if not re.match(r"\d{4}-\d{2}-\d{2}$", end):
            end = "9999-12-31"
        return (start, item["brand"].casefold(), end)

    events.sort(key=calendar_sort_key)
    return {"events": events, "total": len(events)}


def is_listed(row):
    return clean_text(row.get("sku_status_cd")) == "3001" or clean_text(row.get("sku_status_name")) == "上柜"


def aging_bucket_lower(label):
    match = re.match(r"(\d+)", clean_text(label))
    return int(match.group(1)) if match else None


def aging_amount_at_threshold(row, threshold):
    try:
        buckets = json.loads(row.get("aged_amount_buckets") or "{}")
    except (TypeError, json.JSONDecodeError):
        buckets = {}
    total = 0.0
    for label, value in buckets.items():
        lower = aging_bucket_lower(label)
        if lower is not None and lower >= threshold:
            total += num(value)
    return total


def aging_qty_at_threshold(row, threshold):
    try:
        buckets = json.loads(row.get("aged_qty_buckets") or "{}")
    except (TypeError, json.JSONDecodeError):
        buckets = {}
    total = 0.0
    for label, value in buckets.items():
        lower = aging_bucket_lower(label)
        if lower is not None and lower >= threshold:
            total += num(value)
    return total


def inventory_aging_lookup(conn, threshold):
    lookup = {}
    for row in conn.execute("SELECT * FROM inventory_aging_rows"):
        item = dict(row)
        aged_amount = aging_amount_at_threshold(item, threshold)
        aged_qty = aging_qty_at_threshold(item, threshold)
        item["aged_amount_threshold"] = aged_amount
        item["aged_qty_threshold"] = aged_qty
        lookup[(clean_text(item.get("site")), clean_text(item.get("sku")))] = item
    return lookup


def promotion_rows(conn, site=None, erp=None):
    settings = settings_dict(conn)
    direct, quotes, soa = all_context(conn)
    base_rows = canonical_base_rows(conn, site, erp)
    arrival_lookup = stock_increase_lookup(conn, base_rows)
    hero_map = hero_sku_map(base_rows, settings)
    aging_threshold = max(0, int(num(settings.get("aged_inventory_days_min"), 60)))
    aging_lookup = inventory_aging_lookup(conn, aging_threshold)
    result = []
    for row in base_rows:
        canuse = num(row.get("canuse_qtty"))
        intransit = num(row.get("intransit_qtty"))
        listed = is_listed(row)
        has_inventory_or_intransit = canuse > 0 or intransit > 0
        default_hidden = not has_inventory_or_intransit and not listed
        rule = rule_for(row, direct)
        soa_item = active_soa_for(row, soa)
        quote_options = matched_quotes(row, quotes)
        cost = quote_options[0]["net_price"] if quote_options else num(row.get("org_inventory_unit_price"))
        inventory_unit_cost = num(row.get("org_inventory_unit_price"))
        inventory_cost = (canuse + intransit) * inventory_unit_cost
        cost_vat = (
            nullable_num(row.get("org_inventory_unit_price_vat"))
            or (inventory_unit_cost * (1 + settings["vat_rate"]) if inventory_unit_cost else None)
        )
        fcst, _ = forecast(row, settings)
        available_turnover_days = (
            canuse / fcst["daily"]
            if fcst and fcst["daily"] > 0 else None
        )
        turnover_days = (
            (canuse + intransit) / fcst["daily"]
            if fcst and fcst["daily"] > 0 else None
        )
        current = num(row.get("promotion_price")) or num(row.get("jd_price"))
        jd_price = num(row.get("jd_price"))
        history = weighted_history_price(row, settings)
        soa_amount = num(soa_item["soa_amount"]) if soa_item else 0
        msrp = num(soa_item["msrp"], None) if soa_item and soa_item["msrp"] is not None else None
        if rule.get("is_direct") and soa_item and msrp:
            raw_recommended = msrp
            reason_code = "direct_soa_msrp"
        else:
            target_margin = (
                None if rule.get("is_direct")
                else (
                    settings["apple_quote_margin_min"]
                    if clean_text(row.get("brandname_en")).casefold() == "apple"
                    else settings["nondirect_margin_floor"]
                )
            )
            floor = (
                (max(0, cost - soa_amount) / (1 - target_margin)) * (1 + settings["vat_rate"])
                if target_margin is not None and cost > 0 and target_margin < 1 else None
            )
            candidates = [value for value in (history, floor) if value and value > 0]
            if rule.get("is_direct") and msrp:
                candidates.append(msrp)
            raw_recommended = max(candidates) if candidates else current
            reason_code = "history_and_margin_floor"
        recommended = round_price(raw_recommended, settings["price_rounding"])
        current_margin = gross_margin(current, cost, soa_amount, settings["vat_rate"]) if cost else None
        recommended_margin = gross_margin(recommended, cost, soa_amount, settings["vat_rate"]) if cost else None
        promotion_tag_codes = []
        if (
            current_margin is not None
            and current_margin > num(settings.get("promotion_tag_margin_min"), 0.15)
            and inventory_cost > num(settings.get("promotion_tag_inventory_min"), 10000)
            and (
                turnover_days is None
                or turnover_days > num(settings.get("promotion_tag_turnover_min"), 20)
            )
        ):
            promotion_tag_codes.append("promotion_candidate")
        soa_candidates = soa_candidates_for(row, soa)
        msrp_event_keys = [
            soa_event_key(item.get("brand"), item.get("start_date"), item.get("end_date"))
            for item in soa_candidates
            if item.get("msrp") is not None
        ]
        msrp_by_event = {
            soa_event_key(item.get("brand"), item.get("start_date"), item.get("end_date")): num(item.get("msrp"), None)
            for item in soa_candidates
            if item.get("msrp") is not None
        }
        soa_by_event = {
            soa_event_key(item.get("brand"), item.get("start_date"), item.get("end_date")): {
                "msrp": num(item.get("msrp"), None),
                "soa_amount": num(item.get("soa_amount")),
                "start_date": clean_text(item.get("start_date")),
                "end_date": clean_text(item.get("end_date")),
                "soa_cost_vat": quote_gross_price(max(0, cost - num(item.get("soa_amount"))), settings["vat_rate"])
                if cost else None,
            }
            for item in soa_candidates
            if item.get("msrp") is not None
        }
        risk_codes = []
        arrival_item = arrival_lookup.get((row["site"], row["item_sku_id"]))
        aging_item = aging_lookup.get((row["site"], row["item_sku_id"]))
        aged_inventory_amount = num(aging_item.get("aged_amount_threshold")) if aging_item else 0
        aged_inventory_qty = num(aging_item.get("aged_qty_threshold")) if aging_item else 0
        if arrival_item:
            risk_codes.append("new_arrival_yesterday")
        if aged_inventory_amount > 0:
            risk_codes.append("aged_inventory")
        if has_inventory_or_intransit and not listed:
            risk_codes.append("stocked_offshelf")
        if not has_inventory_or_intransit and listed:
            risk_codes.append("empty_listed")
        if canuse > 0 and num(row.get("promotion_price")) <= 0 and jd_price <= 0:
            risk_codes.append("missing_price")
        if canuse > 0 and current > 0 and math.isclose(num(row.get("promotion_price")), jd_price):
            risk_codes.append("price_equals_jd")
        deviation = ((current - recommended) / recommended) if recommended else None
        turnover_limit = num(settings.get("price_competitiveness_turnover_days"))
        if turnover_limit > 0 and (
            canuse > 0
            and (
                available_turnover_days is None
                or available_turnover_days > turnover_limit
            )
        ):
            risk_codes.append("price_competitiveness_doubt")
        if rule.get("is_direct") and msrp and not math.isclose(current, msrp, rel_tol=0, abs_tol=0.01):
            risk_codes.append("direct_msrp_mismatch")
        if soa_item and soa_item.get("end_date"):
            try:
                days_left = (date.fromisoformat(soa_item["end_date"]) - date.today()).days
                if 0 <= days_left <= settings["soa_expiry_alert_days"]:
                    risk_codes.append("soa_expiry")
            except ValueError:
                risk_codes.append("soa_date_invalid")
        result.append({
            "site": row["site"],
            "erp": erp,
            "sku": row["item_sku_id"],
            "name": row["item_sku_name"],
            "brand": row["brandname_en"] or row["brandname_cn"],
            "third_category": row.get("item_third_cate_name"),
            "eans": ", ".join(extract_eans(row.get("upc"), row.get("barcode"))),
            "stock": num(row.get("canuse_qtty")),
            "intransit": intransit,
            "previous_stock": arrival_item["previous_canuse"] if arrival_item else None,
            "stock_delta": arrival_item["delta"] if arrival_item else None,
            "stock_snapshot_date": arrival_item["current_date"] if arrival_item else "",
            "previous_stock_snapshot_date": arrival_item["previous_date"] if arrival_item else "",
            "inventory_cost": inventory_cost,
            "aged_inventory_days_threshold": aging_threshold,
            "aged_inventory_amount": aged_inventory_amount,
            "aged_inventory_qty": aged_inventory_qty,
            "aging_source_file": aging_item.get("source_file") if aging_item else "",
            "aging_source_sheet": aging_item.get("source_sheet") if aging_item else "",
            "available_turnover_days": available_turnover_days,
            "turnover_days": turnover_days,
            "forecast_daily": fcst["daily"] if fcst else None,
            "jd_price": jd_price,
            "current_price": current,
            "history_price": history,
            "cost_net": cost,
            "cost_vat": cost_vat,
            "soa_amount": soa_amount,
            "soa_end": soa_item["end_date"] if soa_item else "",
            "msrp": msrp,
            "is_direct": bool(rule.get("is_direct")),
            "current_margin": current_margin,
            "recommended_price": recommended,
            "recommended_margin": recommended_margin,
            "promotion_tag_codes": promotion_tag_codes,
            "deviation": deviation,
            "reason_code": reason_code,
            "msrp_event_keys": msrp_event_keys,
            "msrp_by_event": msrp_by_event,
            "soa_by_event": soa_by_event,
            "calendar_soa_amount": None,
            "calendar_soa_cost_vat": None,
            "calendar_msrp_active": False,
            "default_hidden": default_hidden,
            "risk_codes": list(dict.fromkeys(risk_codes)),
            "needs_change": bool(risk_codes),
            **hero_map[(row["site"], row["item_sku_id"])],
        })
    return result


def localized_label(mapping, key, lang):
    return mapping.get(key, {}).get(lang) or mapping.get(key, {}).get("zh") or key


def localize_rows(rows, lang):
    separator = "; " if lang == "en" else "；"
    for row in rows:
        row["risk"] = separator.join(
            localized_label(RISK_LABELS, code, lang) for code in row.get("risk_codes", [])
        )
        row["promotion_tag"] = separator.join(
            localized_label(PROMOTION_TAG_LABELS, code, lang)
            for code in row.get("promotion_tag_codes", [])
        )
        if row.get("reason_code"):
            row["reason"] = localized_label(REASON_LABELS, row["reason_code"], lang)
    return rows


def filter_rows(rows, query, module):
    search = clean_text(query.get("search", [""])[0]).casefold()
    risk_only = query.get("risk_only", ["0"])[0] == "1"
    sourcing_only = query.get("sourcing_only", ["0"])[0] == "1"
    clean_only = query.get("clean_only", ["0"])[0] == "1"
    supplier_filter = clean_text(query.get("supplier", [""])[0]).casefold()
    risk_filter = clean_text(query.get("risk", [""])[0])
    hero_filter = clean_text(query.get("hero", [""])[0])
    promotion_tag_filter = clean_text(query.get("promotion_tag", [""])[0])
    msrp_event_filter = clean_text(query.get("msrp_event", [""])[0])
    output = []
    for row in rows:
        haystack = " ".join(clean_text(row.get(key)) for key in ("sku", "name", "brand", "eans", "supplier")).casefold()
        if search and search not in haystack:
            continue
        if module == "promotion" and row.get("default_hidden") and not search and not msrp_event_filter:
            continue
        if risk_only and not row.get("risk_codes"):
            continue
        if clean_only and row.get("risk_codes"):
            continue
        if sourcing_only and not row.get("needs_sourcing"):
            continue
        if supplier_filter and clean_text(row.get("supplier")).casefold() != supplier_filter:
            continue
        if risk_filter and risk_filter not in row.get("risk_codes", []):
            continue
        if hero_filter == "1" and not row.get("is_hero"):
            continue
        if hero_filter == "0" and row.get("is_hero"):
            continue
        if module == "promotion" and promotion_tag_filter == "1" and not row.get("promotion_tag_codes"):
            continue
        if module == "promotion" and promotion_tag_filter == "0" and row.get("promotion_tag_codes"):
            continue
        if module == "promotion" and msrp_event_filter:
            if msrp_event_filter not in row.get("msrp_event_keys", []):
                continue
            row = dict(row)
            event_detail = row.get("soa_by_event", {}).get(msrp_event_filter, {})
            row["msrp"] = event_detail.get("msrp", row.get("msrp_by_event", {}).get(msrp_event_filter))
            row["calendar_soa_amount"] = event_detail.get("soa_amount")
            row["calendar_soa_cost_vat"] = event_detail.get("soa_cost_vat")
            row["calendar_msrp_active"] = True
        if module == "replenishment" and not search and not hero_filter and query.get("needed_only", ["1"])[0] == "1" and not row.get("needs_replenishment"):
            continue
        if module == "promotion" and not search and not hero_filter and not promotion_tag_filter and not msrp_event_filter and query.get("needed_only", ["1"])[0] == "1" and not row.get("needs_change"):
            continue
        output.append(row)
    if module == "replenishment":
        output.sort(key=lambda row: num(row.get("suggested_amount")), reverse=True)
    else:
        output.sort(key=lambda row: num(row.get("inventory_cost")), reverse=True)
    return output


def csv_export(rows, module, lang="zh"):
    if module == "replenishment":
        fields_zh = [
            ("国家", "site"), ("ERP", "erp"), ("SKU", "sku"), ("SKU名称", "name"),
            ("品牌", "brand"), ("EAN", "eans"),
            ("FCST日销", "forecast_daily"), ("FCST数量", "forecast_units"),
            ("可用库存", "canuse"), ("在途", "intransit"), ("建议补货", "suggested_qty"),
            ("建议补货单价", "suggested_unit_cost"), ("建议补货金额", "suggested_amount"),
            ("推荐供应商", "supplier"), ("推荐未税报价", "supplier_price"),
            ("推荐含税报价", "supplier_price_gross"),
            ("参考1供应商", "quote_1_supplier"), ("参考1未税报价", "quote_1_price"),
            ("参考1含税报价", "quote_1_price_gross"),
            ("参考2供应商", "quote_2_supplier"), ("参考2未税报价", "quote_2_price"),
            ("参考2含税报价", "quote_2_price_gross"),
            ("参考3供应商", "quote_3_supplier"), ("参考3未税报价", "quote_3_price"),
            ("参考3含税报价", "quote_3_price_gross"),
            ("报价毛利率", "supplier_margin"), ("是否直供", "is_direct"),
            ("是否HERO SKU", "is_hero"), ("HERO库存金额排名", "hero_inventory_rank"),
            ("HERO FCST销售金额排名", "hero_fcst_sales_rank"),
            ("风险提示", "risk"),
        ]
        fields_en = [
            ("Country", "site"), ("ERP", "erp"), ("SKU", "sku"), ("SKU Name", "name"),
            ("Brand", "brand"), ("EAN", "eans"),
            ("FCST Daily", "forecast_daily"), ("FCST Units", "forecast_units"),
            ("Available", "canuse"), ("In Transit", "intransit"), ("Suggested Qty", "suggested_qty"),
            ("Suggested Unit Cost", "suggested_unit_cost"), ("Suggested Amount", "suggested_amount"),
            ("Recommended Supplier", "supplier"), ("Recommended Net Quote", "supplier_price"),
            ("Recommended Gross Quote", "supplier_price_gross"),
            ("Reference 1 Supplier", "quote_1_supplier"), ("Reference 1 Net Quote", "quote_1_price"),
            ("Reference 1 Gross Quote", "quote_1_price_gross"),
            ("Reference 2 Supplier", "quote_2_supplier"), ("Reference 2 Net Quote", "quote_2_price"),
            ("Reference 2 Gross Quote", "quote_2_price_gross"),
            ("Reference 3 Supplier", "quote_3_supplier"), ("Reference 3 Net Quote", "quote_3_price"),
            ("Reference 3 Gross Quote", "quote_3_price_gross"),
            ("Quote Margin", "supplier_margin"), ("Direct Supply", "is_direct"),
            ("HERO SKU", "is_hero"), ("HERO Inventory Value Rank", "hero_inventory_rank"),
            ("HERO FCST Sales Value Rank", "hero_fcst_sales_rank"),
            ("Risk", "risk"),
        ]
        fields = fields_en if lang == "en" else fields_zh
    else:
        fields_zh = [
            ("国家", "site"), ("ERP", "erp"), ("SKU", "sku"), ("SKU名称", "name"),
            ("品牌", "brand"), ("三级类目", "third_category"), ("EAN", "eans"),
            ("可用库存", "stock"), ("在途", "intransit"),
            ("上一快照可用库存", "previous_stock"), ("可用库存增加", "stock_delta"),
            ("含在途库存金额", "inventory_cost"),
            ("长库龄阈值天数", "aged_inventory_days_threshold"),
            ("长库龄库存金额", "aged_inventory_amount"),
            ("长库龄库存件数", "aged_inventory_qty"),
            ("FCST周转天数", "turnover_days"), ("JD价", "jd_price"), ("当前促销价", "current_price"),
            ("历史参考价", "history_price"), ("未税成本", "cost_net"),
            ("含税成本", "cost_vat"),
            ("SOA", "soa_amount"), ("MSRP", "msrp"),
            ("活动SOA未税", "calendar_soa_amount"),
            ("活动SOA后含税成本", "calendar_soa_cost_vat"),
            ("建议价", "recommended_price"),
            ("当前毛利率", "current_margin"), ("建议毛利率", "recommended_margin"),
            ("推广标签", "promotion_tag"),
            ("是否HERO SKU", "is_hero"), ("HERO库存金额排名", "hero_inventory_rank"),
            ("HERO FCST销售金额排名", "hero_fcst_sales_rank"),
            ("建议依据", "reason"), ("风险提示", "risk"),
        ]
        fields_en = [
            ("Country", "site"), ("ERP", "erp"), ("SKU", "sku"), ("SKU Name", "name"),
            ("Brand", "brand"), ("Third Category", "third_category"), ("EAN", "eans"),
            ("Available", "stock"), ("In Transit", "intransit"),
            ("Previous Available", "previous_stock"), ("Available Increase", "stock_delta"),
            ("Inventory Value incl. In Transit", "inventory_cost"),
            ("Aged Inventory Threshold Days", "aged_inventory_days_threshold"),
            ("Aged Inventory Value", "aged_inventory_amount"),
            ("Aged Inventory Qty", "aged_inventory_qty"),
            ("FCST Turnover Days", "turnover_days"), ("JD Price", "jd_price"),
            ("Current Promotion Price", "current_price"), ("Historical Price", "history_price"),
            ("Net Cost", "cost_net"), ("Gross Cost", "cost_vat"),
            ("SOA", "soa_amount"), ("MSRP", "msrp"),
            ("Calendar SOA Net", "calendar_soa_amount"),
            ("Gross Cost after Calendar SOA", "calendar_soa_cost_vat"),
            ("Recommended Price", "recommended_price"), ("Current Margin", "current_margin"),
            ("Recommended Margin", "recommended_margin"), ("Promotion Tag", "promotion_tag"),
            ("HERO SKU", "is_hero"),
            ("HERO Inventory Value Rank", "hero_inventory_rank"),
            ("HERO FCST Sales Value Rank", "hero_fcst_sales_rank"),
            ("Reason", "reason"), ("Risk", "risk"),
        ]
        fields = fields_en if lang == "en" else fields_zh
    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow([label for label, _ in fields])
    for row in rows:
        rankings = row.get("quote_rankings", [])
        for index in range(3):
            quote = rankings[index] if len(rankings) > index else {}
            row[f"quote_{index + 1}_supplier"] = quote.get("supplier", "")
            row[f"quote_{index + 1}_price"] = quote.get("price", "")
            row[f"quote_{index + 1}_price_gross"] = quote.get("price_gross", "")
        writer.writerow([row.get(key, "") for _, key in fields])
    return ("\ufeff" + output.getvalue()).encode("utf-8")


def promotion_calendar_export(rows, event_keys):
    event_keys = [clean_text(key) for key in event_keys if clean_text(key)]
    event_key_set = set(event_keys)
    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow([
        "Country", "ERP", "SKU", "SKU Name", "Brand", "EAN",
        "Available", "SOA", "SOA Start Date", "SOA End Date",
    ])
    rows_by_event = {key: [] for key in event_keys}
    for row in rows:
        events = row.get("soa_by_event", {})
        for key in event_key_set.intersection(events.keys()):
            rows_by_event.setdefault(key, []).append((row, events[key]))
    for key in event_keys:
        event_rows = sorted(
            rows_by_event.get(key, []),
            key=lambda item: (
                clean_text(item[0].get("brand")).casefold(),
                clean_text(item[0].get("sku")).casefold(),
            ),
        )
        for row, detail in event_rows:
            writer.writerow([
                row.get("site", ""),
                row.get("erp", ""),
                row.get("sku", ""),
                row.get("name", ""),
                row.get("brand", ""),
                row.get("eans", ""),
                row.get("stock", ""),
                detail.get("soa_amount", ""),
                detail.get("start_date", ""),
                detail.get("end_date", ""),
            ])
    return ("\ufeff" + output.getvalue()).encode("utf-8")


def status_payload(conn):
    counts = {}
    for table in ("base_rows", "supplier_quotes", "direct_rules", "soa_rules", "apple_product_master", "inventory_aging_rows"):
        counts[table] = conn.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0]
    logs = [dict(row) for row in conn.execute(
        """SELECT * FROM import_logs
           WHERE import_type NOT IN ('reporting_baseline', 'reporting_inbound')
           ORDER BY id DESC LIMIT 8"""
    )]
    last_base = conn.execute(
        "SELECT MAX(dt_day) AS data_date FROM base_rows"
    ).fetchone()["data_date"]
    quote_suppliers = [dict(row) for row in conn.execute(
        """SELECT q.supplier,
                  COUNT(*) AS quote_count,
                  MAX(q.updated_at) AS last_updated_at,
                  (
                    SELECT latest.source_file
                    FROM supplier_quotes latest
                    WHERE latest.supplier = q.supplier
                    ORDER BY latest.updated_at DESC, latest.source_file DESC
                    LIMIT 1
                  ) AS latest_source_file
           FROM supplier_quotes q
           GROUP BY q.supplier
           ORDER BY LOWER(q.supplier)"""
    )]
    quote_last_updated = conn.execute(
        "SELECT MAX(updated_at) AS last_updated_at FROM supplier_quotes"
    ).fetchone()["last_updated_at"]
    return {
        "counts": counts,
        "logs": logs,
        "base_data_date": last_base,
        "quote_summary": {
            "supplier_count": len(quote_suppliers),
            "last_updated_at": quote_last_updated,
            "suppliers": quote_suppliers,
        },
    }


def query_options(conn):
    sites = [
        row["site"] for row in conn.execute(
            "SELECT DISTINCT site FROM base_rows WHERE site IS NOT NULL AND site <> '' ORDER BY site"
        )
    ]
    return {"sites": sites}


def required_query_context(query):
    site = clean_text(query.get("site", [""])[0])
    erp = clean_text(query.get("erp", [""])[0])
    if not site or not erp:
        raise ValueError("请选择国家并输入ERP账号后再计算")
    return site, erp


def overview_payload(conn, query):
    settings = settings_dict(conn)
    period_raw = query.get("period", ["7"])[0]
    period = int(period_raw) if period_raw in {"7", "14", "30"} else 7
    group_by = query.get("group_by", ["brand"])[0]
    if group_by not in {"site", "team", "brand", "third_category"}:
        group_by = "brand"

    def query_values(name, *, casefold=False):
        values = []
        for raw in query.get(name, []):
            for part in str(raw).split(","):
                value = clean_text(part)
                if value:
                    values.append(value.casefold() if casefold else value)
        return set(values)

    site_filters = query_values("site")
    team_filters = query_values("team")
    brand_filters = query_values("brand")
    erp_filters = query_values("erp", casefold=True)
    first_category_filters = query_values("first_category")

    records = [dict(row) for row in conn.execute(
        """SELECT item_sku_id, item_sku_name, site, team_id,
                  brandname_en, brandname_cn,
                  item_first_cate_name, item_third_cate_name,
                  purchaser_erp_acct, saler_erp_acct,
                  canuse_qtty, stock_qtty, intransit_qtty,
                  jd_price, promotion_price, org_inventory_unit_price,
                  sale_qtty_7days, sale_qtty_14days, sale_qtty_30days,
                  gmv_7days, gmv_14days, gmv_30days,
                  mdse_margin_7days, mdse_margin_14days, mdse_margin_30days,
                  onshelf_instock_days_in7days, onshelf_instock_days_in14days,
                  onshelf_instock_days_in30days
           FROM base_rows"""
    )]
    dimensions = {
        "sites": sorted({clean_text(row["site"]) for row in records if clean_text(row["site"])}, key=str.casefold),
        "teams": sorted({clean_text(row["team_id"]) for row in records if clean_text(row["team_id"])}, key=str.casefold),
        "brands": sorted({
            clean_text(row["brandname_en"] or row["brandname_cn"])
            for row in records if clean_text(row["brandname_en"] or row["brandname_cn"])
        }, key=str.casefold),
        "first_categories": sorted({
            clean_text(row.get("item_first_cate_name"))
            for row in records if clean_text(row.get("item_first_cate_name"))
        }, key=str.casefold),
        "erps": sorted({
            erp for row in records
            for erp in (
                clean_text(row.get("purchaser_erp_acct")),
                clean_text(row.get("saler_erp_acct")),
            )
            if erp
        }, key=str.casefold),
    }
    filtered = []
    comparison_filtered = []
    for row in records:
        brand = clean_text(row["brandname_en"] or row["brandname_cn"]) or "Unknown"
        team = clean_text(row["team_id"]) or "Unassigned"
        site = clean_text(row["site"]) or "Unknown"
        first_category = clean_text(row.get("item_first_cate_name")) or "Unassigned"
        third_category = clean_text(row.get("item_third_cate_name")) or "Unassigned"
        erps = {
            clean_text(row.get("purchaser_erp_acct")).casefold(),
            clean_text(row.get("saler_erp_acct")).casefold(),
        }
        if team_filters and team not in team_filters:
            continue
        if brand_filters and brand not in brand_filters:
            continue
        if first_category_filters and first_category not in first_category_filters:
            continue
        if erp_filters and not erp_filters.intersection(erps):
            continue
        row["_site"] = site
        row["_team"] = team
        row["_brand"] = brand
        row["_first_category"] = first_category
        row["_third_category"] = third_category
        row["_sku"] = clean_text(row["item_sku_id"]) or "Unknown"
        row["_product"] = clean_text(row["item_sku_name"]) or row["_sku"]
        comparison_filtered.append(row)
        if site_filters and site not in site_filters:
            continue
        filtered.append(row)

    sales_field = f"sale_qtty_{period}days"
    gmv_field = f"gmv_{period}days"
    margin_field = f"mdse_margin_{period}days"

    def metrics(rows):
        sales = sum(num(row.get(sales_field)) for row in rows)
        gmv = sum(num(row.get(gmv_field)) for row in rows)
        margin_rows = [row for row in rows if row.get(margin_field) is not None]
        margin_amount = sum(
            num(row.get(gmv_field)) * num(row.get(margin_field))
            for row in margin_rows
        )
        margin_gmv = sum(num(row.get(gmv_field)) for row in margin_rows)
        margin_rate = margin_amount / margin_gmv if margin_gmv else None
        inventory_amount = sum(
            num(row.get("canuse_qtty")) * num(row.get("org_inventory_unit_price"))
            for row in rows
        )
        intransit_amount = sum(
            num(row.get("intransit_qtty")) * num(row.get("org_inventory_unit_price"))
            for row in rows
        )
        fcst_daily = 0.0
        fcst_sales_amount = 0.0
        for row in rows:
            fcst, _ = forecast(row, settings)
            current_price = num(row.get("promotion_price")) or num(row.get("jd_price"))
            if fcst:
                fcst_daily += num(fcst.get("daily"))
                fcst_sales_amount += num(fcst.get("units")) * current_price
        turnover_days = (
            sum(num(row.get("canuse_qtty")) + num(row.get("intransit_qtty")) for row in rows) / fcst_daily
            if fcst_daily > 0 else None
        )
        return {
            "gmv": gmv,
            "sales": sales,
            "margin_amount": margin_amount,
            "margin_rate": margin_rate,
            "inventory_amount": inventory_amount,
            "intransit_amount": intransit_amount,
            "fcst_sales_amount": fcst_sales_amount,
            "fcst_turnover_days": turnover_days,
            "sku_rows": len(rows),
        }

    key_field = {"site": "_site", "team": "_team", "brand": "_brand", "third_category": "_third_category"}[group_by]
    groups = {}
    for row in filtered:
        groups.setdefault(row[key_field], []).append(row)
    rows = []
    for key, group in groups.items():
        row = {"dimension": key, **metrics(group)}
        if group_by == "brand":
            site_breakdown = {}
            for item in group:
                site_breakdown.setdefault(item["_site"], []).append(item)
            row["site_breakdown"] = [
                {"site": site, **metrics(site_group)}
                for site, site_group in sorted(site_breakdown.items(), key=lambda item: item[0].casefold())
            ]
        rows.append(row)
    rows.sort(key=lambda row: row["gmv"], reverse=True)

    site_groups = {}
    brand_site_groups = {}
    category_site_groups = {}
    product_site_groups = {}
    for row in comparison_filtered:
        site_groups.setdefault(row["_site"], []).append(row)
        brand_site_groups.setdefault((row["_site"], row["_brand"]), []).append(row)
        category_site_groups.setdefault((row["_site"], row["_third_category"]), []).append(row)
        product_site_groups.setdefault(
            (row["_site"], row["_brand"], row["_sku"], row["_product"]),
            [],
        ).append(row)

    site_metrics = {site: metrics(group) for site, group in site_groups.items()}

    def comparison_row(site, group, **labels):
        result = metrics(group)
        site_gmv = site_metrics.get(site, {}).get("gmv", 0)
        result.update(labels)
        result["site"] = site
        result["gmv_share"] = result["gmv"] / site_gmv if site_gmv else None
        return result

    brand_comparison = [
        comparison_row(site, group, brand=brand)
        for (site, brand), group in brand_site_groups.items()
    ]
    category_comparison = [
        comparison_row(site, group, category=category)
        for (site, category), group in category_site_groups.items()
    ]
    product_comparison = [
        comparison_row(
            site,
            group,
            brand=brand,
            sku=sku,
            product=product,
        )
        for (site, brand, sku, product), group in product_site_groups.items()
    ]

    def top_per_site(comparison_rows, limit):
        ranked = []
        sites = sorted({row["site"] for row in comparison_rows}, key=str.casefold)
        for site in sites:
            site_rows = [row for row in comparison_rows if row["site"] == site]
            site_rows.sort(key=lambda row: row["gmv"], reverse=True)
            for rank, row in enumerate(site_rows[:limit], 1):
                ranked.append({**row, "rank": rank})
        return ranked

    return {
        "period": period,
        "group_by": group_by,
        "summary": metrics(filtered),
        "rows": rows,
        "site_summary": [
            {"site": site, **site_metrics[site]}
            for site in sorted(site_metrics, key=str.casefold)
        ],
        "brand_comparison": top_per_site(brand_comparison, 10),
        "category_comparison": top_per_site(category_comparison, 10),
        "product_comparison": top_per_site(product_comparison, 15),
        "dimensions": dimensions,
        "filters": {
            "site": sorted(site_filters, key=str.casefold),
            "team": sorted(team_filters, key=str.casefold),
            "brand": sorted(brand_filters, key=str.casefold),
            "erp": sorted(erp_filters, key=str.casefold),
            "first_category": sorted(first_category_filters, key=str.casefold),
        },
    }


REPORTING_WARNING_LABELS = {
    "missing_base": "底表未找到该SKU",
    "sales_constrained": "建议报数销售超过本周可用库存上限",
    "actual_flow_mismatch": "实际库存桥接与最近3周采购单入库无法完全勾稽",
    "inventory_gap_drift": "报数与实际库存差异扩大",
    "inbound_pending": "最近3周仍有采购单入库尚未匹配",
    "negative_inventory_bridge": "实际库存桥接为负，可能存在盘亏、调拨或口径差异",
}


def latest_reporting_period(conn, exclude_id=None):
    if exclude_id is None:
        return conn.execute(
            "SELECT * FROM reporting_periods ORDER BY id DESC LIMIT 1"
        ).fetchone()
    return conn.execute(
        "SELECT * FROM reporting_periods WHERE id < ? ORDER BY id DESC LIMIT 1",
        (exclude_id,),
    ).fetchone()


def recent_iso_weeks(week_label, count=3):
    match = re.fullmatch(r"(\d{4})-W(\d{2})", normalize_week_label(week_label))
    if not match:
        return [normalize_week_label(week_label)]
    monday = date.fromisocalendar(int(match.group(1)), int(match.group(2)), 1)
    result = []
    for offset in range(count - 1, -1, -1):
        current = monday - timedelta(weeks=offset)
        iso_year, iso_week, _ = current.isocalendar()
        result.append(f"{iso_year}-W{iso_week:02d}")
    return result


def allocate_recent_inbound(conn, period, site, sku, implied_inbound, stamp):
    source_weeks = recent_iso_weeks(period["week_label"], 3)
    conn.execute(
        """DELETE FROM reporting_inbound_allocations
           WHERE period_id=? AND site=? AND sku=?""",
        (period["id"], site, sku),
    )
    placeholders = ",".join("?" for _ in source_weeks)
    imported = {
        row["week_label"]: num(row["qty"])
        for row in conn.execute(
            f"""SELECT week_label, SUM(received_qty) AS qty
                FROM reporting_inbound
                WHERE week_label IN ({placeholders}) AND site=? AND sku=?
                GROUP BY week_label""",
            [*source_weeks, site, sku],
        )
    }
    used = {
        row["source_week_label"]: num(row["qty"])
        for row in conn.execute(
            f"""SELECT source_week_label, SUM(recognized_qty) AS qty
                FROM reporting_inbound_allocations
                WHERE source_week_label IN ({placeholders})
                  AND site=? AND sku=? AND period_id<>?
                GROUP BY source_week_label""",
            [*source_weeks, site, sku, period["id"]],
        )
    }
    available = {
        week: max(0, imported.get(week, 0) - used.get(week, 0))
        for week in source_weeks
    }
    remaining = max(0, implied_inbound)
    recognized = 0
    for source_week in source_weeks:
        quantity = min(available[source_week], remaining)
        if quantity <= 0:
            continue
        conn.execute(
            """INSERT INTO reporting_inbound_allocations(
                 period_id, source_week_label, site, sku, recognized_qty, updated_at)
               VALUES (?, ?, ?, ?, ?, ?)""",
            (period["id"], source_week, site, sku, quantity, stamp),
        )
        recognized += quantity
        remaining -= quantity
        if remaining <= 1e-9:
            break
    pending = max(0, sum(available.values()) - recognized)
    return recognized, pending, sum(imported.values())


def reporting_metadata_from_base(base):
    if not base:
        return {"ean": "", "sku_name": "", "brand": ""}
    return {
        "ean": ";".join(extract_eans(base.get("upc"), base.get("barcode"))),
        "sku_name": clean_text(base.get("item_sku_name")),
        "brand": clean_text(base.get("brandname_en") or base.get("brandname_cn")),
    }


def ensure_inbound_reporting_skus(conn, week_label, base_map, stamp):
    for row in conn.execute(
        """SELECT site, sku
           FROM reporting_inbound
           WHERE week_label=?
           GROUP BY site, sku""",
        (week_label,),
    ):
        key = (row["site"], row["sku"])
        meta = reporting_metadata_from_base(base_map.get(key))
        conn.execute(
            """INSERT INTO reporting_skus(
                 site, sku, ean, sku_name, brand,
                 baseline_sales_delta, baseline_inventory_delta,
                 active, created_at, updated_at)
               VALUES (?, ?, ?, ?, ?, 0, 0, 1, ?, ?)
               ON CONFLICT(site, sku) DO UPDATE SET
                 ean=COALESCE(NULLIF(reporting_skus.ean, ''), excluded.ean),
                 sku_name=COALESCE(NULLIF(reporting_skus.sku_name, ''), excluded.sku_name),
                 brand=COALESCE(NULLIF(reporting_skus.brand, ''), excluded.brand),
                 active=1,
                 updated_at=excluded.updated_at""",
            (
                row["site"], row["sku"], meta["ean"], meta["sku_name"], meta["brand"],
                stamp, stamp,
            ),
        )


def zero_previous_reporting_row():
    return {
        "actual_inventory": 0,
        "actual_sales_week": 0,
        "report_inventory": 0,
        "report_sales_week": 0,
    }


def generate_reporting_week(conn, week_label):
    normalized_week = normalize_week_label(week_label)
    if not normalized_week:
        raise ValueError("请输入需要生成的周次")
    existing_period = conn.execute(
        "SELECT * FROM reporting_periods WHERE week_label=?",
        (normalized_week,),
    ).fetchone()
    prior = (
        latest_reporting_period(conn, existing_period["id"])
        if existing_period else latest_reporting_period(conn)
    )
    if prior is None or conn.execute(
        "SELECT COUNT(*) FROM reporting_snapshots WHERE period_id=?",
        (prior["id"],),
    ).fetchone()[0] == 0:
        raise ValueError("请先导入至少一个报数基线周")
    period = existing_period or ensure_reporting_period(conn, normalized_week)
    prior_rows = {
        (row["site"], row["sku"]): dict(row)
        for row in conn.execute(
            "SELECT * FROM reporting_snapshots WHERE period_id=?",
            (prior["id"],),
        )
    }
    base_map = {
        (row["site"], row["item_sku_id"]): row
        for row in canonical_base_rows(conn)
    }
    inbound_map = {
        (row["site"], row["sku"]): num(row["qty"])
        for row in conn.execute(
            """SELECT site, sku, SUM(received_qty) AS qty
               FROM reporting_inbound WHERE week_label=? GROUP BY site, sku""",
            (period["week_label"],),
        )
    }
    settings = settings_dict(conn)
    convergence_weeks = max(
        1, int(num(settings.get("reporting_convergence_weeks"), 4))
    )
    stamp = now_iso()
    ensure_inbound_reporting_skus(conn, period["week_label"], base_map, stamp)
    generated = 0
    for master in conn.execute(
        "SELECT * FROM reporting_skus WHERE active=1 ORDER BY site, sku"
    ):
        key = (master["site"], master["sku"])
        base = base_map.get(key)
        inbound_week = inbound_map.get(key, 0)
        previous = prior_rows.get(key)
        if previous is None:
            if inbound_week <= 0:
                continue
            previous = zero_previous_reporting_row()
        existing = conn.execute(
            """SELECT adjusted FROM reporting_snapshots
               WHERE period_id=? AND site=? AND sku=?""",
            (period["id"], master["site"], master["sku"]),
        ).fetchone()
        if existing and existing["adjusted"]:
            continue
        actual_inventory = num(base.get("canuse_qtty")) if base else 0
        actual_sales_week = num(base.get("sale_qtty_7days")) if base else 0
        inventory_bridge = (
            actual_inventory + actual_sales_week
            - num(previous["actual_inventory"])
            if base else 0
        )
        recognized_inbound, pending_inbound, recent_inbound_pool = (
            allocate_recent_inbound(
                conn, period, master["site"], master["sku"],
                inventory_bridge if inventory_bridge > 0 else 0, stamp,
            )
        )
        historical_inbound = 0
        opening_inventory = num(previous["report_inventory"])
        sales_cap = max(0, opening_inventory + recognized_inbound)
        if base:
            natural_report_inventory = (
                opening_inventory + recognized_inbound - actual_sales_week
            )
            natural_inventory_gap = natural_report_inventory - actual_inventory
            if abs(natural_inventory_gap) < 1e-9:
                convergence_adjustment = 0
            else:
                adjustment_size = min(
                    abs(natural_inventory_gap),
                    math.ceil(abs(natural_inventory_gap) / convergence_weeks),
                )
                convergence_adjustment = math.copysign(
                    adjustment_size, natural_inventory_gap
                )
            target_sales = actual_sales_week + convergence_adjustment
        else:
            target_sales = (
                actual_sales_week + num(master["baseline_sales_delta"])
            )
        target_sales = max(0, target_sales)
        auto_sales = min(target_sales, sales_cap)
        report_inventory = max(
            0, opening_inventory + recognized_inbound - auto_sales
        )
        warnings = []
        if not base:
            warnings.append("missing_base")
        if target_sales > sales_cap:
            warnings.append("sales_constrained")
        if inventory_bridge > 0 and pending_inbound > 0:
            warnings.append("inbound_pending")
        if inventory_bridge < -1e-9:
            warnings.append("negative_inventory_bridge")
        expected_actual_inventory = (
            num(previous["actual_inventory"]) + recognized_inbound
            - actual_sales_week
        )
        if (
            base
            and abs(expected_actual_inventory - actual_inventory) >= 1
        ):
            warnings.append("actual_flow_mismatch")
        current_inventory_delta = report_inventory - actual_inventory
        previous_inventory_delta = (
            num(previous["report_inventory"]) - num(previous["actual_inventory"])
        )
        if abs(current_inventory_delta) > abs(previous_inventory_delta) + 1e-9:
            warnings.append("inventory_gap_drift")
        conn.execute(
            """INSERT INTO reporting_snapshots(
                 period_id, site, sku, ean, sku_name, brand, actual_inventory,
                 actual_sales_week, actual_sales_total, inbound_week, inbound_total,
                 recognized_inbound_week, pending_inbound_total,
                 historical_inbound_week,
                 opening_report_inventory, report_sales_week, report_sales_total,
                 report_inventory, sales_cap, auto_sales_week,
                 auto_report_inventory, warning_codes, adjusted, updated_at)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 0, ?)
               ON CONFLICT(period_id, site, sku) DO UPDATE SET
                 ean=excluded.ean, sku_name=excluded.sku_name, brand=excluded.brand,
                 actual_inventory=excluded.actual_inventory,
                 actual_sales_week=excluded.actual_sales_week,
                 actual_sales_total=excluded.actual_sales_total,
                 inbound_week=excluded.inbound_week,
                 inbound_total=excluded.inbound_total,
                 recognized_inbound_week=excluded.recognized_inbound_week,
                 pending_inbound_total=excluded.pending_inbound_total,
                 historical_inbound_week=excluded.historical_inbound_week,
                 opening_report_inventory=excluded.opening_report_inventory,
                 report_sales_week=excluded.report_sales_week,
                 report_sales_total=excluded.report_sales_total,
                 report_inventory=excluded.report_inventory,
                 sales_cap=excluded.sales_cap,
                 auto_sales_week=excluded.auto_sales_week,
                 auto_report_inventory=excluded.auto_report_inventory,
                 warning_codes=excluded.warning_codes,
                 updated_at=excluded.updated_at""",
            (
                period["id"], master["site"], master["sku"], master["ean"],
                master["sku_name"], master["brand"], actual_inventory,
                actual_sales_week, 0, inbound_week, 0,
                recognized_inbound, pending_inbound,
                historical_inbound,
                opening_inventory, auto_sales, 0,
                report_inventory, sales_cap, auto_sales, report_inventory,
                json.dumps(warnings), stamp,
            ),
        )
        generated += 1
    return period["week_label"], generated


def reporting_payload(conn, query):
    requested = normalize_week_label(query.get("week", [""])[0])
    if requested:
        period = conn.execute(
            "SELECT * FROM reporting_periods WHERE week_label=?", (requested,)
        ).fetchone()
    else:
        period = latest_reporting_period(conn)
    periods = [
        dict(row) for row in conn.execute(
            "SELECT id, week_label, created_at FROM reporting_periods ORDER BY id DESC"
        )
    ]
    if period is None:
        return {"periods": periods, "week": "", "rows": [], "summary": {}, "adjustments": []}
    previous_period = conn.execute(
        """SELECT id, week_label FROM reporting_periods
           WHERE week_label < ? ORDER BY week_label DESC LIMIT 1""",
        (period["week_label"],),
    ).fetchone()
    previous_rows = {}
    if previous_period is not None:
        previous_rows = {
            (row["site"], row["sku"]): dict(row)
            for row in conn.execute(
                "SELECT * FROM reporting_snapshots WHERE period_id=?",
                (previous_period["id"],),
            )
        }
    site_filter = clean_text(query.get("site", [""])[0])
    search = clean_text(query.get("search", [""])[0]).casefold()
    rows = []
    for record in conn.execute(
        "SELECT * FROM reporting_snapshots WHERE period_id=? ORDER BY site, brand, sku",
        (period["id"],),
    ):
        row = dict(record)
        if site_filter and row["site"] != site_filter:
            continue
        if search and search not in " ".join(
            clean_text(row.get(key)).casefold()
            for key in ("site", "sku", "ean", "sku_name", "brand")
        ):
            continue
        codes = json.loads(row["warning_codes"] or "[]")
        row["warning_codes"] = codes
        row["warnings"] = "；".join(REPORTING_WARNING_LABELS.get(code, code) for code in codes)
        row["inventory_gap"] = row["report_inventory"] - row["actual_inventory"]
        previous = previous_rows.get((row["site"], row["sku"]))
        auto_started = (
            previous is None
            and previous_period is not None
            and num(row["inbound_week"]) > 0
            and num(row["opening_report_inventory"]) == 0
        )
        previous_report_sales_week = (
            num(previous["report_sales_week"]) if previous else (0 if auto_started else None)
        )
        previous_actual_sales_week = (
            num(previous["actual_sales_week"]) if previous else (0 if auto_started else None)
        )
        previous_report_inventory = (
            num(previous["report_inventory"]) if previous else (0 if auto_started else None)
        )
        previous_actual_inventory = (
            num(previous["actual_inventory"]) if previous else (0 if auto_started else None)
        )
        row["previous_week"] = previous_period["week_label"] if previous or auto_started else ""
        row["previous_report_sales_week"] = previous_report_sales_week
        row["previous_actual_sales_week"] = previous_actual_sales_week
        row["previous_report_inventory"] = previous_report_inventory
        row["previous_actual_inventory"] = previous_actual_inventory
        row["previous_inventory_gap"] = (
            previous_report_inventory - previous_actual_inventory
            if previous or auto_started else None
        )
        row["report_inventory_change"] = (
            num(row["report_inventory"]) - previous_report_inventory
            if previous or auto_started else None
        )
        row["actual_inventory_change"] = (
            num(row["actual_inventory"]) - previous_actual_inventory
            if previous or auto_started else None
        )
        row["inventory_gap_change"] = (
            row["inventory_gap"] - row["previous_inventory_gap"]
            if previous or auto_started else None
        )
        row["expected_actual_inventory"] = (
            previous_actual_inventory
            + num(row["recognized_inbound_week"])
            - num(row["actual_sales_week"])
            if previous or auto_started else None
        )
        row["actual_reconciliation_diff"] = (
            num(row["actual_inventory"]) - row["expected_actual_inventory"]
            if previous or auto_started else None
        )
        row["expected_report_inventory"] = (
            previous_report_inventory
            + num(row["recognized_inbound_week"])
            - num(row["report_sales_week"])
            if previous or auto_started else None
        )
        row["report_reconciliation_diff"] = (
            num(row["report_inventory"]) - row["expected_report_inventory"]
            if previous or auto_started else None
        )
        rows.append(row)
    summary = {
        "sku_count": len(rows),
        "actual_sales_week": sum(num(row["actual_sales_week"]) for row in rows),
        "report_sales_week": sum(num(row["report_sales_week"]) for row in rows),
        "actual_inventory": sum(num(row["actual_inventory"]) for row in rows),
        "report_inventory": sum(num(row["report_inventory"]) for row in rows),
        "inbound_week": sum(num(row["inbound_week"]) for row in rows),
        "recognized_inbound_week": sum(
            num(row["recognized_inbound_week"]) for row in rows
        ),
        "pending_inbound_total": sum(
            num(row["pending_inbound_total"]) for row in rows
        ),
        "adjusted_count": sum(1 for row in rows if row["adjusted"]),
        "warning_count": sum(1 for row in rows if row["warning_codes"]),
    }
    adjustments = [
        dict(row) for row in conn.execute(
            """SELECT a.*, p.week_label FROM reporting_adjustments a
               JOIN reporting_periods p ON p.id=a.period_id
               WHERE a.period_id=? ORDER BY a.id DESC LIMIT 100""",
            (period["id"],),
        )
    ]
    sites = sorted({row["site"] for row in rows}, key=str.casefold)
    return {
        "periods": periods, "week": period["week_label"], "rows": rows,
        "previous_week": previous_period["week_label"] if previous_period else "",
        "summary": summary, "adjustments": adjustments, "sites": sites,
    }


def excel_column_name(index):
    name = ""
    while index:
        index, remainder = divmod(index - 1, 26)
        name = chr(65 + remainder) + name
    return name


def safe_xml_text(value):
    text = clean_text(value)
    return "".join(
        char for char in text
        if char in "\t\n\r" or ord(char) >= 32
    )


def xlsx_cell_xml(row_index, column_index, value, header=False):
    reference = f"{excel_column_name(column_index)}{row_index}"
    style = ' s="1"' if header else (' s="2"' if column_index >= 4 else "")
    if value is None or value == "":
        return f'<c r="{reference}"{style}/>'
    if isinstance(value, (int, float)) and not isinstance(value, bool):
        return f'<c r="{reference}"{style}><v>{value:g}</v></c>'
    escaped = (
        safe_xml_text(value)
        .replace("&", "&amp;")
        .replace("<", "&lt;")
        .replace(">", "&gt;")
        .replace('"', "&quot;")
    )
    return (
        f'<c r="{reference}" t="inlineStr"{style}>'
        f'<is><t xml:space="preserve">{escaped}</t></is></c>'
    )


def reporting_xlsx(headers, rows):
    row_xml = []
    for row_index, values in enumerate([headers, *rows], 1):
        cells = "".join(
            xlsx_cell_xml(row_index, column_index, value, row_index == 1)
            for column_index, value in enumerate(values, 1)
        )
        row_xml.append(f'<row r="{row_index}">{cells}</row>')
    last_column = excel_column_name(len(headers))
    widths = [
        '<col min="1" max="1" width="18" customWidth="1"/>',
        '<col min="2" max="2" width="16" customWidth="1"/>',
        '<col min="3" max="3" width="42" customWidth="1"/>',
    ]
    if len(headers) > 3:
        widths.append(
            f'<col min="4" max="{len(headers)}" width="18" customWidth="1"/>'
        )
    sheet = f"""<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<worksheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main">
  <dimension ref="A1:{last_column}{len(rows) + 1}"/>
  <sheetViews><sheetView workbookViewId="0"><pane ySplit="1" topLeftCell="A2" activePane="bottomLeft" state="frozen"/></sheetView></sheetViews>
  <cols>{''.join(widths)}</cols>
  <sheetData>{''.join(row_xml)}</sheetData>
  <autoFilter ref="A1:{last_column}{len(rows) + 1}"/>
</worksheet>"""
    styles = """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<styleSheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main">
  <fonts count="2"><font><sz val="11"/><name val="Aptos"/></font><font><b/><color rgb="FFFFFFFF"/><sz val="11"/><name val="Aptos"/></font></fonts>
  <fills count="3"><fill><patternFill patternType="none"/></fill><fill><patternFill patternType="gray125"/></fill><fill><patternFill patternType="solid"><fgColor rgb="FF1F4E78"/><bgColor indexed="64"/></patternFill></fill></fills>
  <borders count="1"><border><left/><right/><top/><bottom/><diagonal/></border></borders>
  <cellStyleXfs count="1"><xf numFmtId="0" fontId="0" fillId="0" borderId="0"/></cellStyleXfs>
  <cellXfs count="3"><xf numFmtId="0" fontId="0" fillId="0" borderId="0" xfId="0"/><xf numFmtId="0" fontId="1" fillId="2" borderId="0" xfId="0" applyFont="1" applyFill="1" applyAlignment="1"><alignment horizontal="center"/></xf><xf numFmtId="0" fontId="0" fillId="0" borderId="0" xfId="0" applyAlignment="1"><alignment horizontal="right"/></xf></cellXfs>
  <cellStyles count="1"><cellStyle name="Normal" xfId="0" builtinId="0"/></cellStyles>
</styleSheet>"""
    output = io.BytesIO()
    with zipfile.ZipFile(output, "w", zipfile.ZIP_DEFLATED) as archive:
        archive.writestr("[Content_Types].xml", """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types"><Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/><Default Extension="xml" ContentType="application/xml"/><Override PartName="/xl/workbook.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet.main+xml"/><Override PartName="/xl/worksheets/sheet1.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.worksheet+xml"/><Override PartName="/xl/styles.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.styles+xml"/></Types>""")
        archive.writestr("_rels/.rels", """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="xl/workbook.xml"/></Relationships>""")
        archive.writestr("xl/workbook.xml", """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<workbook xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main" xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships"><sheets><sheet name="Brand Weekly Report" sheetId="1" r:id="rId1"/></sheets></workbook>""")
        archive.writestr("xl/_rels/workbook.xml.rels", """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/worksheet" Target="worksheets/sheet1.xml"/><Relationship Id="rId2" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/styles" Target="styles.xml"/></Relationships>""")
        archive.writestr("xl/worksheets/sheet1.xml", sheet)
        archive.writestr("xl/styles.xml", styles)
    return output.getvalue()


def safe_report_filename(value):
    name = re.sub(r'[\\/:*?"<>|\x00-\x1f]+', "_", clean_text(value))
    name = name.strip(" ._") or "Unspecified Brand"
    return name[:80]


def reporting_brand_package(conn, week_label, site_filter=""):
    week = normalize_week_label(week_label)
    if not week:
        raise ValueError("请选择需要导出的报数周次")
    selected = conn.execute(
        "SELECT id, week_label FROM reporting_periods WHERE week_label=?", (week,)
    ).fetchone()
    if selected is None:
        raise ValueError("未找到该周报数")
    periods = [
        dict(row) for row in conn.execute(
            """SELECT id, week_label FROM reporting_periods
               WHERE week_label <= ? ORDER BY week_label""",
            (week,),
        )
    ]
    period_ids = [period["id"] for period in periods]
    if not period_ids:
        raise ValueError("没有可导出的历史报数")
    placeholders = ",".join("?" for _ in period_ids)
    params = list(period_ids)
    site_sql = ""
    if site_filter:
        site_sql = " AND site=?"
        params.append(site_filter)
    records = [
        dict(row) for row in conn.execute(
            f"""SELECT period_id, site, sku, ean, sku_name, brand,
                       report_inventory, report_sales_week
                FROM reporting_snapshots
                WHERE period_id IN ({placeholders}){site_sql}
                ORDER BY brand, sku, period_id""",
            params,
        )
    ]
    if not records:
        raise ValueError("当前周次和Site筛选下没有品牌报数")
    week_by_id = {period["id"]: period["week_label"] for period in periods}
    period_rank = {period["id"]: index for index, period in enumerate(periods)}
    latest_by_sku = {}
    for record in records:
        sku = clean_text(record["sku"])
        current = latest_by_sku.get(sku)
        if current is None or period_rank[record["period_id"]] >= current["_rank"]:
            latest_by_sku[sku] = {
                "brand": clean_text(record["brand"]) or "Unspecified Brand",
                "ean": clean_text(record["ean"]),
                "name": clean_text(record["sku_name"]),
                "_rank": period_rank[record["period_id"]],
            }
    brands = {}
    for record in records:
        sku_key = clean_text(record["sku"])
        latest = latest_by_sku[sku_key]
        brand = latest["brand"]
        item = brands.setdefault(brand, {}).setdefault(sku_key, {
            "ean": latest["ean"],
            "sku": sku_key,
            "name": latest["name"],
            "weeks": {},
        })
        week_values = item["weeks"].setdefault(
            week_by_id[record["period_id"]], {"inventory": 0, "sales": 0}
        )
        week_values["inventory"] += num(record["report_inventory"])
        week_values["sales"] += num(record["report_sales_week"])
    headers = ["EAN", "SKU", "Product Name"]
    for period in periods:
        headers.extend([
            f'{period["week_label"]} Reported Closing Inventory',
            f'{period["week_label"]} Reported Sales',
        ])
    package = io.BytesIO()
    used_names = set()
    with zipfile.ZipFile(package, "w", zipfile.ZIP_DEFLATED) as archive:
        for brand in sorted(brands, key=str.casefold):
            rows = []
            for item in sorted(brands[brand].values(), key=lambda row: row["sku"]):
                values = [item["ean"], item["sku"], item["name"]]
                for period in periods:
                    week_values = item["weeks"].get(period["week_label"], {})
                    values.extend([
                        week_values.get("inventory"),
                        week_values.get("sales"),
                    ])
                rows.append(values)
            base_name = safe_report_filename(brand)
            filename = f"{base_name}.xlsx"
            suffix = 2
            while filename.casefold() in used_names:
                filename = f"{base_name}_{suffix}.xlsx"
                suffix += 1
            used_names.add(filename.casefold())
            archive.writestr(filename, reporting_xlsx(headers, rows))
    return package.getvalue(), len(brands)


def adjust_reporting_row(conn, payload):
    week = normalize_week_label(payload.get("week"))
    site = clean_text(payload.get("site"))
    sku = clean_text(payload.get("sku"))
    reason = clean_text(payload.get("reason"))
    requested_sales = nullable_num(payload.get("report_sales_week"))
    if not week or not site or not sku or requested_sales is None:
        raise ValueError("周次、国家、SKU和报数销售不能为空")
    if not reason:
        raise ValueError("调数原因不能为空")
    period = conn.execute(
        "SELECT * FROM reporting_periods WHERE week_label=?", (week,)
    ).fetchone()
    if period is None:
        raise ValueError("未找到该周报数")
    row = conn.execute(
        """SELECT * FROM reporting_snapshots
           WHERE period_id=? AND site=? AND sku=?""",
        (period["id"], site, sku),
    ).fetchone()
    if row is None:
        raise ValueError("未找到该SKU报数记录")
    requested_sales = max(0, requested_sales)
    if requested_sales > num(row["sales_cap"]) + 1e-9:
        raise ValueError(f"本周报数销售不能超过 {num(row['sales_cap']):g}")
    new_inventory = (
        num(row["opening_report_inventory"])
        + num(row["recognized_inbound_week"])
        - requested_sales
    )
    if new_inventory < -1e-9:
        raise ValueError("调整后报数库存不能为负数")
    stamp = now_iso()
    conn.execute(
        """INSERT INTO reporting_adjustments(
             period_id, site, sku, old_sales_week, new_sales_week,
             old_report_inventory, new_report_inventory, reason, created_at)
           VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)""",
        (
            period["id"], site, sku, row["report_sales_week"], requested_sales,
            row["report_inventory"], new_inventory, reason, stamp,
        ),
    )
    conn.execute(
        """UPDATE reporting_snapshots
           SET report_sales_week=?, report_inventory=?,
               adjusted=1, updated_at=?
           WHERE period_id=? AND site=? AND sku=?""",
        (
            requested_sales, new_inventory, stamp,
            period["id"], site, sku,
        ),
    )
    return {"message": "调数已保存", "report_inventory": new_inventory}


class Handler(SimpleHTTPRequestHandler):
    server_version = "JoybuyOps/1.0"

    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=str(STATIC_DIR), **kwargs)

    def log_message(self, fmt, *args):
        try:
            sys.stdout.write("[%s] %s\n" % (self.log_date_time_string(), fmt % args))
        except Exception:
            pass

    def send_json(self, payload, status=200):
        body = json.dumps(payload, ensure_ascii=False, allow_nan=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Cache-Control", "no-store")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def send_bytes(self, body, content_type, filename=None):
        self.send_response(200)
        self.send_header("Content-Type", content_type)
        if filename:
            quoted = urllib.parse.quote(filename)
            self.send_header("Content-Disposition", f"attachment; filename*=UTF-8''{quoted}")
        self.send_header("Cache-Control", "no-store")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def end_headers(self):
        if self.path == "/" or self.path.endswith((".html", ".js", ".css")):
            self.send_header("Cache-Control", "no-cache, no-store, must-revalidate")
        super().end_headers()

    def parse_json(self):
        length = int(self.headers.get("Content-Length", 0))
        return json.loads(self.rfile.read(length) or b"{}")

    def uploaded_file(self):
        form = cgi.FieldStorage(
            fp=self.rfile,
            headers=self.headers,
            environ={"REQUEST_METHOD": "POST", "CONTENT_TYPE": self.headers.get("Content-Type", "")},
        )
        field = form["file"] if "file" in form else None
        if field is None or not getattr(field, "filename", ""):
            raise ValueError("请选择文件")
        return Path(field.filename).name, field.file.read()

    def do_GET(self):
        parsed = urllib.parse.urlparse(self.path)
        query = urllib.parse.parse_qs(parsed.query)
        try:
            if parsed.path == "/api/status":
                with db_connect() as conn:
                    self.send_json(status_payload(conn))
                return
            if parsed.path == "/api/settings":
                with db_connect() as conn:
                    self.send_json(settings_dict(conn))
                return
            if parsed.path == "/api/country-overview":
                with db_connect() as conn:
                    self.send_json(overview_payload(conn, query))
                return
            if parsed.path == "/api/promotion-calendar":
                with db_connect() as conn:
                    self.send_json(promotion_calendar_payload(conn, query))
                return
            if parsed.path == "/api/promotion-calendar/export":
                event_keys = query.get("event", [])
                if not event_keys:
                    raise ValueError("Please select at least one SOA event")
                site, erp = required_query_context(query)
                with db_connect() as conn:
                    rows = promotion_rows(conn, site, erp)
                    data = promotion_calendar_export(rows, event_keys)
                self.send_bytes(
                    data,
                    "text/csv; charset=utf-8",
                    f"promotion_calendar_soa_{date.today().isoformat()}.csv",
                )
                return
            if parsed.path == "/api/query-options":
                with db_connect() as conn:
                    self.send_json(query_options(conn))
                return
            if parsed.path == "/api/reporting":
                self.send_json({"error": "Brand Reporting has been retired"}, 410)
                return
            if parsed.path == "/api/replenishment":
                lang = query.get("lang", ["zh"])[0]
                site, erp = required_query_context(query)
                with db_connect() as conn:
                    all_rows = replenishment_rows(conn, site, erp)
                    rows = localize_rows(filter_rows(all_rows, query, "replenishment"), lang)
                suppliers = sorted({
                    row["supplier"] for row in all_rows if row.get("supplier")
                }, key=str.casefold)
                risk_types = [
                    {"code": code, "label": localized_label(RISK_LABELS, code, lang)}
                    for code in RISK_LABELS
                    if any(code in row.get("risk_codes", []) for row in all_rows)
                ]
                self.send_json({
                    "rows": rows, "total": len(rows), "suppliers": suppliers,
                    "risk_types": risk_types, "site": site, "erp": erp,
                })
                return
            if parsed.path == "/api/promotions":
                lang = query.get("lang", ["zh"])[0]
                site, erp = required_query_context(query)
                with db_connect() as conn:
                    all_rows = promotion_rows(conn, site, erp)
                    rows = localize_rows(filter_rows(all_rows, query, "promotion"), lang)
                risk_types = [
                    {"code": code, "label": localized_label(RISK_LABELS, code, lang)}
                    for code in RISK_LABELS
                    if any(code in row.get("risk_codes", []) for row in all_rows)
                ]
                self.send_json({
                    "rows": rows, "total": len(rows), "risk_types": risk_types,
                    "site": site, "erp": erp,
                })
                return
            if parsed.path == "/api/apple-focus":
                lang = query.get("lang", ["zh"])[0]
                site, erp = required_query_context(query)
                with db_connect() as conn:
                    all_rows = apple_focus_rows(conn, site, erp)
                    rows = annotate_apple_focus_metrics(
                        filter_apple_focus_rows(all_rows, query)
                    )
                    rows = localize_rows(rows, lang)
                options = {
                    "brands": sorted({row["master_brand"] for row in all_rows if row.get("master_brand")}, key=str.casefold),
                    "models": sorted({row["apple_model"] for row in all_rows if row.get("apple_model")}, key=str.casefold),
                    "marketing_flags": sorted({row["marketing_flag"] for row in all_rows if row.get("marketing_flag")}, key=str.casefold),
                    "npis": sorted({row["npi"] for row in all_rows if row.get("npi")}, key=str.casefold),
                    "suppliers": sorted({row["supplier"] for row in all_rows if row.get("supplier")}, key=str.casefold),
                }
                self.send_json({
                    "rows": rows,
                    "total": len(rows),
                    "options": options,
                    "site": site,
                    "erp": erp,
                })
                return
            if parsed.path == "/api/apple-focus/export":
                lang = query.get("lang", ["zh"])[0]
                site, erp = required_query_context(query)
                with db_connect() as conn:
                    all_rows = apple_focus_rows(conn, site, erp)
                    rows = annotate_apple_focus_metrics(
                        filter_apple_focus_rows(all_rows, query)
                    )
                    rows = localize_rows(rows, lang)
                    data = apple_focus_xlsx(rows, lang)
                self.send_bytes(
                    data,
                    "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                    f"brand_focus_{site}_{date.today().isoformat()}.xlsx",
                )
                return
            if parsed.path == "/api/reporting/brand-package":
                self.send_json({"error": "Brand Reporting has been retired"}, 410)
                return
            if parsed.path == "/api/template":
                kind = query.get("kind", [""])[0]
                if kind == "direct":
                    with db_connect() as conn:
                        self.send_bytes(
                            current_direct_rules_csv(conn),
                            "text/csv; charset=utf-8",
                            "current_direct_rules.csv",
                        )
                elif kind in {"apple_master", "brand_master"}:
                    with db_connect() as conn:
                        self.send_bytes(
                            current_apple_master_csv(conn),
                            "text/csv; charset=utf-8",
                            "current_brand_master.csv",
                        )
                else:
                    self.send_bytes(template_csv(kind), "text/csv; charset=utf-8", f"{kind}_template.csv")
                return
            if parsed.path == "/api/export":
                module = query.get("module", [""])[0]
                lang = query.get("lang", ["zh"])[0]
                site, erp = required_query_context(query)
                with db_connect() as conn:
                    source = (
                        replenishment_rows(conn, site, erp)
                        if module == "replenishment"
                        else promotion_rows(conn, site, erp)
                    )
                    rows = localize_rows(filter_rows(source, query, module), lang)
                self.send_bytes(csv_export(rows, module, lang), "text/csv; charset=utf-8",
                                f"{module}_{date.today().isoformat()}.csv")
                return
            super().do_GET()
        except Exception as exc:
            self.send_json({"error": str(exc)}, 400)

    def do_POST(self):
        parsed = urllib.parse.urlparse(self.path)
        try:
            if parsed.path.startswith("/api/import/"):
                kind = parsed.path.rsplit("/", 1)[-1]
                if kind in {"reporting_baseline", "reporting_inbound"}:
                    raise ValueError("Brand Reporting has been retired")
                filename, data = self.uploaded_file()
                handlers = {
                    "base": import_base,
                    "quotes": import_quotes,
                    "apple_master": import_apple_master,
                    "brand_master": import_apple_master,
                    "direct": import_direct_rules,
                    "soa": import_soa,
                    "inventory_aging": import_inventory_aging,
                }
                if kind not in handlers:
                    raise ValueError("未知导入类型")
                self.send_json(handlers[kind](filename, data))
                return
            if parsed.path == "/api/reporting/generate":
                self.send_json({"error": "Brand Reporting has been retired"}, 410)
                return
            if parsed.path == "/api/reporting/adjust":
                self.send_json({"error": "Brand Reporting has been retired"}, 410)
                return
            self.send_json({"error": "Not found"}, 404)
        except Exception as exc:
            self.send_json({"error": str(exc)}, 400)

    def do_PUT(self):
        parsed = urllib.parse.urlparse(self.path)
        try:
            if parsed.path != "/api/settings":
                self.send_json({"error": "Not found"}, 404)
                return
            payload = self.parse_json()
            with db_connect() as conn:
                for key, value in payload.items():
                    if key not in DEFAULT_SETTINGS:
                        continue
                    conn.execute(
                        """INSERT INTO settings(key, value, updated_at) VALUES (?, ?, ?)
                           ON CONFLICT(key) DO UPDATE SET value=excluded.value, updated_at=excluded.updated_at""",
                        (key, json.dumps(value), now_iso()),
                    )
            self.send_json({"message": "参数已保存"})
        except Exception as exc:
            self.send_json({"error": str(exc)}, 400)

    def do_DELETE(self):
        parsed = urllib.parse.urlparse(self.path)
        query = urllib.parse.parse_qs(parsed.query)
        try:
            if parsed.path == "/api/quotes":
                self.send_json(clear_quotes(query.get("supplier", [""])[0]))
                return
            self.send_json({"error": "Not found"}, 404)
        except Exception as exc:
            self.send_json({"error": str(exc)}, 400)


def import_sample_files(base_path, quote_path):
    if base_path:
        path = Path(base_path)
        print(import_base(path.name, path.read_bytes()))
    if quote_path:
        path = Path(quote_path)
        print(import_quotes(path.name, path.read_bytes()))


def main():
    parser = argparse.ArgumentParser(description="Joybuy 补货与促销工作台")
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=8765)
    parser.add_argument("--no-browser", action="store_true")
    parser.add_argument("--import-base")
    parser.add_argument("--import-quotes")
    args = parser.parse_args()
    init_db()
    if args.import_base or args.import_quotes:
        import_sample_files(args.import_base, args.import_quotes)
        return
    server = ThreadingHTTPServer((args.host, args.port), Handler)
    url = f"http://{args.host}:{args.port}"
    print(f"Joybuy 工作台已启动：{url}")
    if not args.no_browser:
        threading.Timer(0.8, lambda: webbrowser.open(url)).start()
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\n已停止")
    finally:
        server.server_close()


if __name__ == "__main__":
    main()
