"""
exporter/excel_exporter.py
──────────────────────────
Generates a formatted multi-sheet Excel workbook from the list of extracted records.

Sheets:
  1. Index        – colour-coded master element list
  2. Full Specs   – all fields in a flat table
  3. By Category  – elements grouped by inferred category
"""

from pathlib import Path
from typing import List, Dict, Any
from collections import defaultdict

from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.utils import get_column_letter


# ── Style constants ────────────────────────────────────────────────────────────
HDR_FILL  = PatternFill("solid", fgColor="1F3864")
HDR_FONT  = Font(bold=True, color="FFFFFF", size=11, name="Arial")
BODY_FONT = Font(name="Arial", size=9)
THIN      = Side(style="thin", color="B0B0B0")
BORDER    = Border(left=THIN, right=THIN, top=THIN, bottom=THIN)

CATEGORY_COLORS: Dict[str, str] = {
    "Servers":       "D9E1F2",
    "Networking":    "E2EFDA",
    "Security":      "FCE4D6",
    "Transceivers":  "FFF2CC",
    "Software":      "E9E9E9",
    "Management":    "F0DCFF",
    "Physical":      "FDE9D9",
    "Endpoints":     "D9F2E6",
    "Other":         "F5F5F5",
}

# Display order for columns in the Full Specs sheet
COLUMN_ORDER = [
    "sr_no", "element_name", "category",
    "Physical Dimension / Form Factor", "Processor / CPU", "Memory / RAM",
    "Boot Storage", "Data Storage", "Network Interface / NIC",
    "Baseboard Management", "RAID Controller", "Power Supply",
    "OS / Virtualization Compliance", "General Features",
    "Throughput / Switching Capacity", "Port Configuration",
    "Firewall Throughput", "VPN / IPSec Throughput",
    "Concurrent Sessions / Connections", "Latency", "Routing Protocols",
    "High Availability", "Management", "Warranty",
    "Compliance / Standards", "Power Consumption",
    "Accessories", "Key Specifications",
]

COLUMN_HEADERS = {
    "sr_no":         "Sr. No.",
    "element_name":  "Element Name",
    "category":      "Category",
}


class ExcelExporter:
    def __init__(self, records: List[Dict[str, Any]], section_info: Dict):
        self.records = records
        self.section_info = section_info
        self.wb = Workbook()

    def save(self, path: str):
        self._build_index_sheet()
        self._build_specs_sheet()
        self._build_category_sheet()
        self.wb.save(path)

    # ── Sheet 1: Index ─────────────────────────────────────────────────────────
    def _build_index_sheet(self):
        ws = self.wb.active
        ws.title = "Index"

        section_title = self.section_info.get("section_title", "Technical Specifications")
        self._write_title(ws, f"Section V – Technical Specifications: Element Index", 1, 4)

        headers = ["Sr. No.", "Element Name", "Category", "No. of Fields Extracted"]
        self._write_header_row(ws, 2, headers)

        ws.column_dimensions["A"].width = 8
        ws.column_dimensions["B"].width = 46
        ws.column_dimensions["C"].width = 18
        ws.column_dimensions["D"].width = 24

        for i, rec in enumerate(self.records):
            row = i + 3
            cat = rec.get("category", "Other")
            fill = _cat_fill(cat)
            field_count = len([k for k, v in rec.items() if v and k not in ("sr_no", "element_name", "category")])

            values = [rec.get("sr_no", i+1), rec.get("element_name", ""), cat, field_count]
            for c, val in enumerate(values, 1):
                cell = ws.cell(row=row, column=c, value=val)
                cell.fill = fill
                cell.border = BORDER
                cell.font = BODY_FONT
                if c in (1, 3, 4):
                    cell.alignment = Alignment(horizontal="center", vertical="center")

    # ── Sheet 2: Full Specs Flat Table ─────────────────────────────────────────
    def _build_specs_sheet(self):
        ws = self.wb.create_sheet("Technical Specifications")

        # Gather all unique keys across all records
        all_keys = list(COLUMN_ORDER)
        for rec in self.records:
            for k in rec:
                if k not in all_keys:
                    all_keys.append(k)

        # Title row
        self._write_title(ws, "Section V – Technical Specifications: Full Structured Data", 1, len(all_keys))

        # Header row
        display_headers = [COLUMN_HEADERS.get(k, k) for k in all_keys]
        self._write_header_row(ws, 2, display_headers)

        # Set column widths
        col_widths = {1: 8, 2: 38, 3: 15}
        for c in range(4, len(all_keys) + 1):
            col_widths[c] = 38
        for c, w in col_widths.items():
            ws.column_dimensions[get_column_letter(c)].width = w

        # Data rows
        for i, rec in enumerate(self.records):
            row = i + 3
            cat = rec.get("category", "Other")
            fill = _cat_fill(cat)
            ws.row_dimensions[row].height = 65

            for c, key in enumerate(all_keys, 1):
                val = rec.get(key, "")
                cell = ws.cell(row=row, column=c, value=val)
                cell.fill = fill
                cell.border = BORDER
                cell.font = BODY_FONT
                cell.alignment = Alignment(wrap_text=True, vertical="top")

    # ── Sheet 3: By Category ───────────────────────────────────────────────────
    def _build_category_sheet(self):
        ws = self.wb.create_sheet("By Category")
        self._write_title(ws, "Technical Specifications – Grouped by Category", 1, 3)

        cat_groups: Dict[str, list] = defaultdict(list)
        for rec in self.records:
            cat_groups[rec.get("category", "Other")].append(rec)

        ws.column_dimensions["A"].width = 8
        ws.column_dimensions["B"].width = 40
        ws.column_dimensions["C"].width = 78

        cur_row = 3
        for cat, recs in cat_groups.items():
            # Category banner
            ws.merge_cells(f"A{cur_row}:C{cur_row}")
            cell = ws.cell(row=cur_row, column=1, value=f"▶  {cat}  ({len(recs)} items)")
            cell.font = Font(bold=True, size=11, color="FFFFFF", name="Arial")
            cell.fill = PatternFill("solid", fgColor="1F3864")
            cell.alignment = Alignment(vertical="center", indent=1)
            ws.row_dimensions[cur_row].height = 22
            cur_row += 1

            # Sub-header
            for c, h in enumerate(["#", "Element Name", "Key Specification Summary"], 1):
                cell = ws.cell(row=cur_row, column=c, value=h)
                cell.font = Font(bold=True, size=10, color="FFFFFF", name="Arial")
                cell.fill = PatternFill("solid", fgColor="2E5090")
                cell.border = BORDER
            cur_row += 1

            fill = _cat_fill(cat)
            for rec in recs:
                # Build a one-line summary of the most informative field
                summary = _best_summary(rec)

                ws.cell(row=cur_row, column=1, value=rec.get("sr_no", "")).fill = fill
                n = ws.cell(row=cur_row, column=2, value=rec.get("element_name", ""))
                n.fill = fill; n.font = BODY_FONT
                s = ws.cell(row=cur_row, column=3, value=summary)
                s.fill = fill; s.font = BODY_FONT
                s.alignment = Alignment(wrap_text=True, vertical="top")

                for c in range(1, 4):
                    ws.cell(row=cur_row, column=c).border = BORDER
                ws.row_dimensions[cur_row].height = 55
                cur_row += 1

            cur_row += 1  # blank spacer

    # ── Helpers ────────────────────────────────────────────────────────────────
    def _write_title(self, ws, title: str, row: int, col_span: int):
        ws.merge_cells(f"A{row}:{get_column_letter(col_span)}{row}")
        cell = ws.cell(row=row, column=1, value=title)
        cell.font = Font(bold=True, size=13, color="1F3864", name="Arial")
        cell.alignment = Alignment(horizontal="center", vertical="center")
        ws.row_dimensions[row].height = 28

    def _write_header_row(self, ws, row: int, headers: list):
        for c, h in enumerate(headers, 1):
            cell = ws.cell(row=row, column=c, value=h)
            cell.font = HDR_FONT
            cell.fill = HDR_FILL
            cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
            cell.border = BORDER
        ws.row_dimensions[row].height = 36


def _cat_fill(cat: str) -> PatternFill:
    color = CATEGORY_COLORS.get(cat, "F5F5F5")
    return PatternFill("solid", fgColor=color)


def _best_summary(rec: Dict) -> str:
    """Pick the most informative field value as a one-line summary."""
    priority = [
        "Processor / CPU", "Physical Dimension / Form Factor", "Memory / RAM",
        "Throughput / Switching Capacity", "Firewall Throughput",
        "Port Configuration", "Key Specifications",
    ]
    for key in priority:
        val = rec.get(key, "")
        if val:
            return (val[:250] + "…") if len(val) > 250 else val
    # Last resort: first non-empty non-meta field
    for k, v in rec.items():
        if k not in ("sr_no", "element_name", "category") and v:
            return str(v)[:250]
    return ""
