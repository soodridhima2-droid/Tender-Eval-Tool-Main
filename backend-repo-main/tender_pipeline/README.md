# Tender Technical Specification Extraction Pipeline

Automatically extracts structured data from the **Technical Specifications section** of tender/bid PDF documents and exports it to Excel (and optionally JSON).

---

## Project Structure

```
tender_pipeline/
├── pipeline.py              ← Main entry point (run this)
├── requirements.txt
│
├── extractor/
│   └── pdf_extractor.py     ← Stage 1: PDF → raw text
│
├── parser/
│   ├── section_detector.py  ← Stage 2: Locate the Tech Specs section
│   ├── element_splitter.py  ← Stage 3a: Split section into numbered elements
│   └── field_extractor.py   ← Stage 3b: Extract structured fields per element
│
├── exporter/
│   ├── excel_exporter.py    ← Stage 4: Write formatted .xlsx
│   └── json_exporter.py    ← Stage 4 (optional): Write .json
│
└── tests/
    └── test_pipeline.py     ← Unit tests
```

---

## Installation

```bash
pip install pdfplumber openpyxl
# Also install poppler-utils for fallback text extraction:
# Ubuntu/Debian: sudo apt-get install poppler-utils
# macOS:         brew install poppler
```

---

## Usage

### Command Line

```bash
# Basic usage — outputs <filename>_tech_specs.xlsx
python pipeline.py Tender_bid.pdf

# Specify output file + also export JSON + verbose logging
python pipeline.py Tender_bid.pdf --out output.xlsx --json output.json --verbose
```

### As a Python Module

```python
from pipeline import run_pipeline

records = run_pipeline(
    pdf_path="Tender_bid.pdf",
    out_xlsx="output.xlsx",
    out_json="output.json",   # optional
    verbose=True
)

# records is a list of dicts, one per element:
for rec in records:
    print(rec["element_name"], rec.get("Processor / CPU", ""))
```

---

## Pipeline Stages

| Stage | Module | What it does |
|-------|--------|-------------|
| 1 | `pdf_extractor.py` | Extracts raw text using `pdfplumber` (fallback: `pdftotext`) |
| 2 | `section_detector.py` | Locates "Section V: Technical Specifications" using regex patterns |
| 3a | `element_splitter.py` | Splits into numbered elements (e.g. "1. Server (Category-1)") |
| 3b | `field_extractor.py` | Extracts fields: Processor, Memory, Storage, Ports, Throughput, etc. |
| 4 | `excel_exporter.py` | Writes a 3-sheet colour-coded Excel workbook |

---

## Output Excel Sheets

| Sheet | Contents |
|-------|----------|
| **Index** | Master list of all elements with category and field count |
| **Technical Specifications** | Full flat table — all elements × all fields |
| **By Category** | Elements grouped by: Servers, Networking, Security, Management, Physical, Endpoints, Software, Transceivers |

---

## Extending the Pipeline

### Add a new field to extract
In `parser/field_extractor.py`, add an entry to `FIELD_DEFS`:
```python
("Your Field Name",
 [r"YourLabel", r"AltLabel"],
 True),
```

### Support a new section header format
In `parser/section_detector.py`, add to `SECTION_HEADER_PATTERNS`:
```python
r"Your Section Title Pattern",
```

### Add a new export format (e.g. CSV)
Create `exporter/csv_exporter.py` following the same interface as `json_exporter.py`, then wire it into `pipeline.py`.

---

## Running Tests

```bash
python tests/test_pipeline.py
# or with pytest:
python -m pytest tests/ -v
```
