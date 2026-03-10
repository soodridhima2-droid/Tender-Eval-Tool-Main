"""
parser/element_splitter.py
──────────────────────────
Splits the technical specifications section into individual elements.

Supported formats:
  1. Server
  1 Server
  1) Server
  1 - Server
  12. DR Spine Switch
  31 Remote Router Firewall

Fallback mode:
  If no numbered headings are detected, the parser extracts long lines
  as pseudo-elements so the pipeline never fails.
"""

import re
from typing import List, Dict


# ─────────────────────────────────────────────────────────────
# Flexible element heading detection
# ─────────────────────────────────────────────────────────────

ELEMENT_HEADING = re.compile(
    r"(?:^|\n)\s*(\d{1,3})\s*[\.\)\-]?\s+([A-Za-z][^\n]{3,120})",
    re.MULTILINE
)

# Detect sub-options such as:
#   2A (Option A)
#   2B (Option B)
#   Option I / Option II
SUBELEMENT_MARKER = re.compile(
    r"^\s{0,10}(\d+[A-Z])\s+(?:OR\s+)?\(",
    re.MULTILINE
)


class ElementSplitter:

    def __init__(self, section_text: str):
        self.text = section_text or ""

    def split(self) -> List[Dict]:
        """
        Split section text into specification elements.
        """

        if not self.text.strip():
            return []

        matches = list(ELEMENT_HEADING.finditer(self.text))

        print("Checking element matches...")
        print("Matches found:", len(matches))

        elements = []

        # ─────────────────────────────────────────────
        # Normal numbered element extraction
        # ─────────────────────────────────────────────

        if matches:

            for i, m in enumerate(matches):

                start = m.start()
                end = matches[i + 1].start() if i + 1 < len(matches) else len(self.text)

                raw_name = m.group(2).strip()

                if _is_noise(raw_name):
                    continue

                block_text = self.text[start:end]

                elements.append({
                    "number": m.group(1),
                    "raw_name": _clean_name(raw_name),
                    "text": block_text,
                    "has_subelements": bool(SUBELEMENT_MARKER.search(block_text))
                })

            print("Elements extracted:", len(elements))
            return elements

        # ─────────────────────────────────────────────
        # Fallback extraction
        # ─────────────────────────────────────────────

        print("⚠ No numbered elements detected. Running fallback extraction.")

        lines = [
            l.strip()
            for l in self.text.split("\n")
            if len(l.strip()) > 40
        ]

        fallback_elements = []

        for i, line in enumerate(lines[:25]):

            if _is_noise(line):
                continue

            fallback_elements.append({
                "number": str(i + 1),
                "raw_name": _clean_name(line[:80]),
                "text": line,
                "has_subelements": False
            })

        print("Fallback elements extracted:", len(fallback_elements))

        return fallback_elements


# ─────────────────────────────────────────────────────────────
# Noise filtering
# ─────────────────────────────────────────────────────────────

def _is_noise(name: str) -> bool:
    """
    Filter out table column headers, page numbers, etc.
    """

    noise_patterns = [

        r"^\d+\s*\|\s*P\s*a\s*g\s*e",        # "72 | P a g e"
        r"^(?:description|specification|compliance|reference|sr\.?\s*no)",
        r"^page\s+\d+",
        r"^\s*$"
    ]

    for p in noise_patterns:
        if re.match(p, name.strip(), re.IGNORECASE):
            return True

    return len(name.strip()) < 4


# ─────────────────────────────────────────────────────────────
# Clean element names
# ─────────────────────────────────────────────────────────────

def _clean_name(name: str) -> str:
    """
    Normalize whitespace and strip trailing table column noise.
    """

    name = re.sub(r"\s+", " ", name).strip()

    name = re.sub(
        r"\s+(Marked|Highlighted|Compliance|Reference|Yes/No).*$",
        "",
        name,
        flags=re.IGNORECASE
    )

    return name