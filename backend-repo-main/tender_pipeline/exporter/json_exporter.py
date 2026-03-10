"""
exporter/json_exporter.py
─────────────────────────
Exports extracted records to a structured JSON file.
"""

import json
from pathlib import Path
from typing import List, Dict, Any
from datetime import datetime


class JSONExporter:
    def __init__(self, records: List[Dict[str, Any]], section_info: Dict):
        self.records = records
        self.section_info = section_info

    def save(self, path: str):
        output = {
            "metadata": {
                "generated_at": datetime.now().isoformat(),
                "section": self.section_info.get("section_title", "Technical Specifications"),
                "total_elements": len(self.records),
            },
            "elements": self.records,
        }
        Path(path).write_text(json.dumps(output, indent=2, ensure_ascii=False), encoding="utf-8")
