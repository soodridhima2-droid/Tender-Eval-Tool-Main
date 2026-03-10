
# # python -m uvicorn main:app --host 0.0.0.0 --port 8000 --reload
# # python -m uvicorn main:app --host 0.0.0.0 --port 8000 --reload
# # python -m pip install fastapi uvicorn camelot-py[cv] pandas requests python-multipart pydantic

# """
# main.py — FastAPI backend for the ERNET Tender Evaluation System
# ================================================================
# POST /extract
#   Body: { tender_url, response_url }
#   Returns: list of scored spec dicts
# """

# from fastapi import FastAPI, HTTPException
# from fastapi.middleware.cors import CORSMiddleware
# from pydantic import BaseModel
# import difflib
# import re

# from tender_pipeline.extractor.pdf_extractor import PDFExtractor
# from tender_pipeline.parser.section_detector import SectionDetector
# from tender_pipeline.parser.element_splitter import ElementSplitter
# from tender_pipeline.parser.field_extractor import FieldExtractor

# app = FastAPI(title="Tender Evaluation API")

# app.add_middleware(
#     CORSMiddleware,
#     allow_origins=["*"],
#     allow_methods=["*"],
#     allow_headers=["*"],
# )


# # ── Request / Response models ──────────────────────────────────────────────────

# class ExtractRequest(BaseModel):
#     tender_url: str     # Supabase signed URL for the tender PDF
#     response_url: str   # Supabase signed URL for the bidder response PDF


# class SpecResult(BaseModel):
#     spec_name: str
#     description: str | None
#     tender_value: str | None
#     response_value: str | None
#     match_score: float
#     match_status: str           # "MATCH" | "PARTIAL" | "NO MATCH"
#     mismatch_factors: str | None


# # ── Pipeline helpers ───────────────────────────────────────────────────────────

# def extract_specs(pdf_url: str) -> dict[str, dict]:
#     """
#     Run the pipeline on a PDF URL.
#     Returns { normalised_element_name -> record_dict }.
#     Falls back to a full-text scan if no structured section is detected
#     (common in response/bid documents).
#     """
#     with PDFExtractor(pdf_url) as extractor:
#         raw_text = extractor.extract()

#     detector = SectionDetector(raw_text)
#     section_text, _ = detector.detect()

#     text_to_split = section_text if section_text else raw_text

#     elements = ElementSplitter(text_to_split).split()
#     fe = FieldExtractor()
#     result = {}
#     for el in elements:
#         rec = fe.extract(el)
#         key = _normalise(rec["element_name"])
#         result[key] = rec

#     elements = ElementSplitter(text_to_split).split()
#     print("Elements detected:", len(elements))
#     return result


# def _normalise(name: str) -> str:
#     name = name.lower()
#     name = re.sub(r"[^a-z0-9\s]", " ", name)
#     return re.sub(r"\s+", " ", name).strip()


# def _best_match_key(query: str, candidates: dict) -> str | None:
#     matches = difflib.get_close_matches(query, candidates.keys(), n=1, cutoff=0.45)
#     return matches[0] if matches else None


# def _spec_value(rec: dict) -> str:
#     priority = [
#         "Processor / CPU", "Memory / RAM", "Throughput / Switching Capacity",
#         "Physical Dimension / Form Factor", "Data Storage", "Boot Storage",
#         "Firewall Throughput", "Port Configuration", "Key Specifications",
#     ]
#     for key in priority:
#         val = rec.get(key, "")
#         if val:
#             return val
#     for k, v in rec.items():
#         if k not in ("sr_no", "element_name", "category") and v:
#             return str(v)
#     return ""


# def _score(tender_val: str, response_val: str) -> tuple[float, str, str]:
#     if not tender_val or not response_val:
#         return 0.0, "NO MATCH", "Missing value in tender or response"

#     ratio = difflib.SequenceMatcher(None, tender_val.lower(), response_val.lower()).ratio()
#     score = round(ratio * 100, 2)

#     if score >= 80:
#         return score, "MATCH", ""
#     elif score >= 50:
#         return score, "PARTIAL", _mismatch_factors(tender_val, response_val)
#     else:
#         return score, "NO MATCH", _mismatch_factors(tender_val, response_val)


# def _mismatch_factors(a: str, b: str) -> str:
#     factors = []

#     nums_a = set(re.findall(r"\d+\.?\d*", a))
#     nums_b = set(re.findall(r"\d+\.?\d*", b))
#     if nums_a - nums_b or nums_b - nums_a:
#         factors.append("Numeric specification mismatch")

#     gen_words = ["gen", "ddr4", "ddr5", "sas", "nvme", "tb", "gb", "mhz", "ghz", "gbps", "tbps"]
#     kw_a = {w for w in gen_words if w in a.lower()}
#     kw_b = {w for w in gen_words if w in b.lower()}
#     diff_kw = (kw_a - kw_b) | (kw_b - kw_a)
#     if diff_kw:
#         factors.append(f"Technology keyword mismatch: {', '.join(sorted(diff_kw))}")

#     return "; ".join(factors) if factors else "General specification mismatch"


# # ── Endpoints ──────────────────────────────────────────────────────────────────

# @app.post("/extract", response_model=list[SpecResult])
# async def extract(req: ExtractRequest):
#     try:
#         tender_specs = extract_specs(req.tender_url)
#     except Exception as e:
#         raise HTTPException(status_code=422, detail=f"Failed to extract tender PDF: {e}")

#     if not tender_specs:
#         raise HTTPException(
#             status_code=422,
#             detail="Could not detect any specifications in the tender PDF."
#         )

#     try:
#         response_specs = extract_specs(req.response_url)
#     except Exception as e:
#         raise HTTPException(status_code=422, detail=f"Failed to extract response PDF: {e}")

#     results = []
#     for norm_name, t_rec in tender_specs.items():
#         element_name = t_rec["element_name"]
#         tender_val   = _spec_value(t_rec)

#         r_key        = _best_match_key(norm_name, response_specs)
#         r_rec        = response_specs.get(r_key, {}) if r_key else {}
#         response_val = _spec_value(r_rec) if r_rec else ""

#         score, status, factors = _score(tender_val, response_val)

#         results.append(SpecResult(
#             spec_name        = element_name,
#             description      = element_name,
#             tender_value     = tender_val or None,
#             response_value   = response_val or None,
#             match_score      = score,
#             match_status     = status,
#             mismatch_factors = factors or None,
#         ))

#     return results


# @app.get("/health")
# def health():
#     return {"status": "ok"}




from fastapi import FastAPI
from pydantic import BaseModel
from fastapi.middleware.cors import CORSMiddleware

import camelot
import pandas as pd
import requests
import tempfile
import re
import os

app = FastAPI()

# Allow frontend requests
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# -----------------------------
# Request schema
# -----------------------------

class ExtractRequest(BaseModel):
    tender_url: str
    response_url: str


# -----------------------------
# TABLE EXTRACTION FUNCTION
# -----------------------------

def extract_tables_from_signed_url(pdf_url):

    response = requests.get(pdf_url)
    response.raise_for_status()

    # Camelot requires file path
    with tempfile.NamedTemporaryFile(delete=False, suffix=".pdf") as tmp:
        tmp.write(response.content)
        pdf_path = tmp.name

    tables = camelot.read_pdf(pdf_path, pages="all", flavor="lattice")

    print(f"Found {len(tables)} tables")

    elements = {}
    current_element = "Unknown"

    for t in tables:

        df = t.df

        # Clean text
        df = df.applymap(
            lambda x: x.strip().replace("\n", " ") if isinstance(x, str) else x
        )

        if df.shape[0] < 2:
            continue

        # Detect section titles like Server 1
        first_cell = str(df.iloc[0, 0])

        match = re.search(r"(Server\s*\d+)", first_cell, re.IGNORECASE)

        if match:
            current_element = match.group(1)

            if current_element not in elements:
                elements[current_element] = []

            df = df.iloc[1:]

        # Detect header row
        header = df.iloc[0].tolist()

        header = [
            h.strip() if isinstance(h, str) and h.strip() != "" else f"column_{i}"
            for i, h in enumerate(header)
        ]

        data = df.iloc[1:].reset_index(drop=True)

        # Fix column mismatch
        if len(header) != data.shape[1]:
            header = [f"column_{i}" for i in range(data.shape[1])]

        data.columns = header

        # Normalize column names
        column_map = {}

        for col in data.columns:

            c = col.lower()

            if "description" in c:
                column_map[col] = "Description"

            elif "spec" in c:
                column_map[col] = "Specification"

            elif "reference" in c:
                column_map[col] = "Marked/ Highlighted  Cross  Reference  of  Specification  with  reference page no."

            elif "compliance" in c:
                column_map[col] = "Compliance  (Yes/No)"

        data = data.rename(columns=column_map)

        required_cols = [
            "Description",
            "Specification",
            "Marked/ Highlighted  Cross  Reference  of  Specification  with  reference page no.",
            "Compliance  (Yes/No)"
        ]

        for col in required_cols:
            if col not in data.columns:
                data[col] = ""

        data = data[required_cols]

        rows = data.to_dict(orient="records")

        elements.setdefault(current_element, []).extend(rows)

    return elements


# -----------------------------
# API ENDPOINT
# -----------------------------

@app.post("/extract")
async def extract(req: ExtractRequest):

    print("Downloading and extracting tender file...")
    tender_data = extract_tables_from_signed_url(req.tender_url)

    print("Downloading and extracting response file...")
    response_data = extract_tables_from_signed_url(req.response_url)

    # flatten element dictionaries into arrays
    tender_rows = []
    for section in tender_data.values():
        tender_rows.extend(section)

    response_rows = []
    for section in response_data.values():
        response_rows.extend(section)

    return {
        "tender_spec": tender_rows,
        "bid_response": response_rows
    }