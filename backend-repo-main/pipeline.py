"""
Tender Technical Specification Extraction Pipeline
===================================================
Entry point. Orchestrates extract → parse → export.

Accepts a local file path OR any HTTP/HTTPS URL (including Supabase signed URLs).

Usage:
    python pipeline.py <pdf_path_or_url> [--out <output.xlsx>] [--json <output.json>] [--verbose]

Examples:
    python pipeline.py Tender_bid.pdf --out output.xlsx --verbose
    python pipeline.py "https://<project>.supabase.co/storage/v1/object/sign/..." --out output.xlsx
"""

import argparse
import sys
import time
from pathlib import Path

from extractor.pdf_extractor import PDFExtractor, _is_url
from parser.section_detector import SectionDetector
from parser.element_splitter import ElementSplitter
from parser.field_extractor import FieldExtractor
from exporter.excel_exporter import ExcelExporter
from exporter.json_exporter import JSONExporter


def run_pipeline(source: str, out_xlsx: str = None, out_json: str = None, verbose: bool = False):
    """
    Run the full extraction pipeline.

    Parameters
    ----------
    source   : Local file path OR Supabase/HTTP signed URL to the PDF.
    out_xlsx : Output Excel file path. Defaults to <filename>_tech_specs.xlsx.
    out_json : (Optional) also write a JSON export to this path.
    verbose  : Print stage-by-stage progress.
    """
    if not out_xlsx:
        out_xlsx = "tender_tech_specs.xlsx" if _is_url(source) else f"{Path(source).stem}_tech_specs.xlsx"

    if not _is_url(source) and not Path(source).exists():
        print(f"[ERROR] File not found: {source}")
        sys.exit(1)

    t0 = time.time()
    _log(f"Pipeline started  ({'URL' if _is_url(source) else 'local file'})", verbose)

    # ── Stage 1: Extract raw text ─────────────────────────────────────────────
    _log("Stage 1/4 — Extracting text from PDF...", verbose)
    try:
        with PDFExtractor(source) as extractor:
            raw_text = extractor.extract()
            _log(f"  Extracted {len(raw_text):,} chars across {extractor.page_count} pages", verbose)
    except (FileNotFoundError, RuntimeError, ValueError) as e:
        print(f"[ERROR] {e}")
        sys.exit(1)

    # ── Stage 2: Detect section ───────────────────────────────────────────────
    _log("Stage 2/4 — Detecting Technical Specifications section...", verbose)
    detector = SectionDetector(raw_text)
    section_text, section_info = detector.detect()
    if section_text is None:
        print("[ERROR] Could not locate a Technical Specifications section.")
        print("  Hint: The PDF must contain text like 'Technical Specification' or 'Section V'.")
        sys.exit(1)
    _log(f"  Found: '{section_info['section_title']}' ({section_info['char_count']:,} chars)", verbose)

    # ── Stage 3: Split & extract fields ──────────────────────────────────────
    _log("Stage 3/4 — Splitting elements and extracting fields...", verbose)
    elements = ElementSplitter(section_text).split()
    _log(f"  Detected {len(elements)} elements", verbose)

    field_extractor = FieldExtractor()
    records = []
    for i, element in enumerate(elements):
        record = field_extractor.extract(element)
        records.append(record)
        if verbose:
            print(f"    [{i+1}/{len(elements)}] {record['element_name'][:60]}")

    # ── Stage 4: Export ───────────────────────────────────────────────────────
    _log("Stage 4/4 — Exporting...", verbose)
    ExcelExporter(records, section_info).save(out_xlsx)
    _log(f"  Excel → {out_xlsx}", verbose)

    if out_json:
        JSONExporter(records, section_info).save(out_json)
        _log(f"  JSON  → {out_json}", verbose)

    elapsed = time.time() - t0
    print(f"\n✓ Done in {elapsed:.1f}s — {len(records)} elements extracted → {out_xlsx}")
    return records


def _log(msg, verbose):
    if verbose:
        print(msg)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="Extract structured tech specs from a tender PDF (local path or signed URL)."
    )
    parser.add_argument("source", help="Local PDF path or HTTP/HTTPS URL (e.g. Supabase signed URL)")
    parser.add_argument("--out",  help="Output Excel path (default: tender_tech_specs.xlsx)")
    parser.add_argument("--json", help="Also export JSON to this path", metavar="JSON_PATH")
    parser.add_argument("--verbose", "-v", action="store_true", help="Show detailed progress")
    args = parser.parse_args()

    run_pipeline(args.source, out_xlsx=args.out, out_json=args.json, verbose=args.verbose)