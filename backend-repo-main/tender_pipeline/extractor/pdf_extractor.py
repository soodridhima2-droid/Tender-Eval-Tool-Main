"""
extractor/pdf_extractor.py
──────────────────────────
Extracts raw text from a PDF. Accepts either:
  - A local file path  (str or Path)
  - An HTTP/HTTPS URL  (including Supabase signed URLs)

When a URL is given the PDF is streamed into a NamedTemporaryFile so the
rest of the pipeline never needs to know the difference.

Primary extraction:  pdfplumber  (layout-aware)
Fallback extraction: pdftotext   (poppler-utils)
"""

import subprocess
import tempfile
import urllib.request
import urllib.error
from pathlib import Path

import pdfplumber


def _is_url(source: str) -> bool:
    return isinstance(source, str) and source.startswith(("http://", "https://"))


class PDFExtractor:
    """
    Extract full text from a PDF supplied as a local path or a signed URL.

    Parameters
    ----------
    source : str | Path
        Local file path  →  "/data/tender.pdf"
        Supabase URL     →  "https://<project>.supabase.co/storage/v1/object/sign/..."
        Any HTTPS URL    →  "https://example.com/doc.pdf?token=..."
    """

    def __init__(self, source):
        self._source = str(source)
        self._tmp_file = None        # holds NamedTemporaryFile when source is a URL
        self.pdf_path: Path | None = None
        self.page_count = 0

    def extract(self) -> str:
        """Download (if needed) and extract text. Returns the full document text."""
        self.pdf_path = self._resolve_path()
        text = self._extract_pdfplumber()
        if not text.strip():
            text = self._extract_pdftotext()
        return text

    def close(self):
        """Delete the temp file if one was created for a URL source."""
        if self._tmp_file is not None:
            try:
                Path(self._tmp_file.name).unlink(missing_ok=True)
            except Exception:
                pass
            self._tmp_file = None

    # ── context-manager support  (with PDFExtractor(url) as e: …) ──────────
    def __enter__(self):
        return self

    def __exit__(self, *_):
        self.close()

    # ── internals ────────────────────────────────────────────────────────────

    def _resolve_path(self) -> Path:
        """Return a local Path to the PDF, downloading first if source is a URL."""
        if not _is_url(self._source):
            p = Path(self._source)
            if not p.exists():
                raise FileNotFoundError(f"PDF not found: {p}")
            return p

        print(f"  Downloading PDF from URL…")
        self._tmp_file = tempfile.NamedTemporaryFile(suffix=".pdf", delete=False)
        tmp_path = Path(self._tmp_file.name)

        try:
            req = urllib.request.Request(
                self._source,
                headers={"User-Agent": "tender-pipeline/1.0"},
            )
            with urllib.request.urlopen(req, timeout=120) as resp:
                content_type = resp.headers.get("Content-Type", "")
                if "html" in content_type.lower():
                    raise ValueError(
                        f"URL returned HTML instead of a PDF. "
                        f"The signed URL may have expired.\nContent-Type: {content_type}"
                    )
                chunk_size = 1024 * 256   # 256 KB
                total = 0
                while True:
                    chunk = resp.read(chunk_size)
                    if not chunk:
                        break
                    self._tmp_file.write(chunk)
                    total += len(chunk)
            self._tmp_file.flush()
            self._tmp_file.close()
            print(f"  Downloaded {total / 1_048_576:.1f} MB → {tmp_path.name}")
            return tmp_path

        except urllib.error.HTTPError as e:
            raise RuntimeError(
                f"HTTP {e.code} downloading PDF.\n"
                f"Supabase signed URLs expire — regenerate one and retry.\n"
                f"URL: {self._source[:120]}…"
            ) from e
        except urllib.error.URLError as e:
            raise RuntimeError(f"Network error downloading PDF: {e.reason}") from e

    def _extract_pdfplumber(self) -> str:
        pages = []
        try:
            with pdfplumber.open(self.pdf_path) as pdf:
                self.page_count = len(pdf.pages)
                for page in pdf.pages:
                    t = page.extract_text(layout=True) or ""
                    pages.append(t)
        except Exception as e:
            print(f"  [warn] pdfplumber failed: {e}")
        return "\f".join(pages)

    def _extract_pdftotext(self) -> str:
        """Fallback: pdftotext (poppler-utils) with layout preservation."""
        try:
            with tempfile.NamedTemporaryFile(suffix=".txt", delete=False) as tmp:
                txt_path = tmp.name
            result = subprocess.run(
                ["pdftotext", "-layout", str(self.pdf_path), txt_path],
                capture_output=True, text=True,
            )
            if result.returncode == 0:
                return Path(txt_path).read_text(encoding="utf-8", errors="replace")
        except FileNotFoundError:
            print("  [warn] pdftotext not found. Install poppler-utils for fallback extraction.")
        except Exception as e:
            print(f"  [warn] pdftotext failed: {e}")
        return ""