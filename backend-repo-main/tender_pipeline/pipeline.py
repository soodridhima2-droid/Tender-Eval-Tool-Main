"""
Tender Technical Specification Extraction Pipeline
===================================================
Entry point. Orchestrates extract → parse → export.

Usage:
    python pipeline.py <pdf_path> [--out <output.xlsx>] [--json] [--verbose]

Example:
    python pipeline.py Tender_bid.pdf --out output.xlsx --json
"""

import argparse
import sys
import time
from pathlib import Path

from extractor.pdf_extractor import PDFExtractor
from parser.section_detector import SectionDetector
from parser.element_splitter import ElementSplitter
from parser.field_extractor import FieldExtractor
from exporter.excel_exporter import ExcelExporter
from exporter.json_exporter import JSONExporter


def run_pipeline(pdf_path: str, out_xlsx: str = None, out_json: str = None, verbose: bool = False):
    pdf_path = Path(pdf_path)
    if not pdf_path.exists():
        print(f"[ERROR] File not found: {pdf_path}")
        sys.exit(1)

    stem = pdf_path.stem
    out_xlsx = out_xlsx or f"{stem}_tech_specs.xlsx"
    
    t0 = time.time()
    _log(f"Pipeline started for: {pdf_path.name}", verbose)

    # ── Stage 1: Extract raw text from PDF ────────────────────────
    _log("Stage 1/4 — Extracting text from PDF...", verbose)
    extractor = PDFExtractor(pdf_path)
    raw_text = extractor.extract()
    _log(f"  Extracted {len(raw_text):,} characters across {extractor.page_count} pages", verbose)

    # ── Stage 2: Detect and isolate Technical Specifications section ─
    _log("Stage 2/4 — Detecting Technical Specifications section...", verbose)
    detector = SectionDetector(raw_text)
    section_text, section_info = detector.detect()
    if section_text is None:
        print("[ERROR] Could not locate a Technical Specifications section.")
        print("  Hint: Check that the PDF contains text like 'Technical Specification' or 'Section V'.")
        sys.exit(1)
    _log(f"  Found section: '{section_info['section_title']}' "
         f"({section_info['char_count']:,} chars)", verbose)

    # ── Stage 3: Split into elements & extract structured fields ──
    _log("Stage 3/4 — Splitting elements and extracting fields...", verbose)
    splitter = ElementSplitter(section_text)
    elements = splitter.split()
    _log(f"  Detected {len(elements)} elements", verbose)

    extractor_f = FieldExtractor()
    records = []
    for i, element in enumerate(elements):
        record = extractor_f.extract(element)
        records.append(record)
        if verbose:
            print(f"    [{i+1}/{len(elements)}] {record['element_name'][:60]}")

    # ── Stage 4: Export ───────────────────────────────────────────
    _log("Stage 4/4 — Exporting...", verbose)
    ExcelExporter(records, section_info).save(out_xlsx)
    _log(f"  Excel saved → {out_xlsx}", verbose)

    if out_json:
        JSONExporter(records, section_info).save(out_json)
        _log(f"  JSON  saved → {out_json}", verbose)

    elapsed = time.time() - t0
    print(f"\n✓ Done in {elapsed:.1f}s — {len(records)} elements extracted → {out_xlsx}")
    return records


def _log(msg, verbose):
    if verbose:
        print(msg)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Extract structured tech specs from a tender PDF.")
    parser.add_argument("pdf", help="Path to the tender PDF file")
    parser.add_argument("--out", help="Output Excel file path (default: <pdf_name>_tech_specs.xlsx)")
    parser.add_argument("--json", help="Also export JSON to this path", metavar="JSON_PATH")
    parser.add_argument("--verbose", "-v", action="store_true", help="Show detailed progress")
    args = parser.parse_args()

    run_pipeline(args.pdf, out_xlsx=args.out, out_json=args.json, verbose=args.verbose)
