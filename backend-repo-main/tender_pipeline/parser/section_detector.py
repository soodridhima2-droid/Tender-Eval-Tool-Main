"""
parser/section_detector.py
──────────────────────────
Locates the Technical Specifications section within extracted PDF text.

Strategy (in order of confidence):
  1. Look for explicit section markers like "Section V: Technical Specifications"
     or "Annexure-B (Section V: Revised Technical Specifications)"
  2. Look for a heading line containing "Technical Specification" near the top
     of a page boundary (form-feed character \f)
  3. Fall back to the first occurrence of numbered items that look like
     a spec table (Description / Specification columns)
"""

import re
from typing import Optional, Tuple, Dict


# ── Patterns ordered by confidence ────────────────────────────────────────────

# High-confidence: labelled section headers
SECTION_HEADER_PATTERNS = [
    r"(?:Section\s+V[:\s–\-]+(?:Revised\s+)?Technical\s+Specifications?)",
    r"Annexure[-\s]*B[^)]*Technical\s+Specifications?",
    r"\f\s{0,10}Technical\s+Specification\s*\n",

    # Flexible detection
    r"Technical\s+Specifications?",
    r"Minimum\s+Technical\s+Specifications?",
    r"Technical\s+Requirements?",
    r"Technical\s+Bid\s+Specifications?",
    r"Specification\s+Sheet",
    r"Compliance\s+Sheet",
]

# Markers that signal the END of the tech spec section
SECTION_END_PATTERNS = [
    r"Section\s+VI[:\s–\-]+Qualification",
    r"Section\s+VII[:\s–\-]+Scope",
    r"Section\s+VIII[:\s–\-]+Service",
    r"Form\s*3\s*[:\-]\s*Technical\s+Specification",
    r"\f\s*Form\s*\d",
]


class SectionDetector:
    def __init__(self, full_text: str):
        self.text = full_text

    def detect(self) -> Tuple[Optional[str], Dict]:
        """
        Returns (section_text, info_dict).
        section_text is None if detection fails.
        """
        start_pos, title = self._find_start()
        if start_pos is None:
            return None, {}

        end_pos = self._find_end(start_pos)
        section_text = self.text[start_pos:end_pos]

        info = {
            "section_title": title,
            "start_char": start_pos,
            "end_char": end_pos,
            "char_count": len(section_text),
        }
        return section_text, info

    def _find_start(self) -> Tuple[Optional[int], str]:
        # Try high-confidence patterns first
        for pattern in SECTION_HEADER_PATTERNS:
            m = re.search(pattern, self.text, re.IGNORECASE)
            if m:
                # Move to the end of this header line so element parsing starts cleanly
                pos = m.end()
                title = self.text[m.start():m.end()].strip().replace("\n", " ")
                # Advance past any blank lines / page separators
                skip = re.match(r"[\s\f]*", self.text[pos:])
                if skip:
                    pos += skip.end()
                return pos, title

        # Fallback: look for first numbered element that looks like a spec
        m = re.search(r"\n\s*1\.\s+(?:Server|Switch|Router|Firewall)", self.text, re.IGNORECASE)
        if m:
            return m.start(), "Technical Specifications (auto-detected)"

        return None, ""

    def _find_end(self, start_pos: int) -> int:
        """Return the character index of the section end, or end-of-text."""
        for pattern in SECTION_END_PATTERNS:
            m = re.search(pattern, self.text[start_pos:], re.IGNORECASE)
            if m:
                return start_pos + m.start()
        return len(self.text)
