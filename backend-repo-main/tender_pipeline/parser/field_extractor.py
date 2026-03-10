"""
parser/field_extractor.py
─────────────────────────
Extracts structured key-value fields from a single element's raw text block.

Field extraction uses a cascaded strategy:
  1. Label-anchored regex   – known field labels (e.g. "Processor", "Memory")
  2. Colon-split heuristic  – "Label: value" pairs on the same line
  3. Summary fallback       – first N meaningful lines as "Key Specifications"

Each record is returned as a flat dict ready for tabular export.
"""

import re
from typing import Dict, Any, List


# ── Field definitions ──────────────────────────────────────────────────────────
# Each entry: (output_key, list_of_label_aliases, stop_at_next_label)
# Order matters: earlier fields consume text before later ones.

FIELD_DEFS: List[tuple] = [
    ("Physical Dimension / Form Factor",
     [r"Physical\s*(?:dimension|size|form\s*factor)", r"Form\s*Factor"],
     True),
    ("Processor / CPU",
     [r"Processor", r"CPU"],
     True),
    ("Memory / RAM",
     [r"Memory", r"RAM"],
     True),
    ("Boot Storage",
     [r"Boot\s*Storage\s*(?:subsystem)?"],
     True),
    ("Data Storage",
     [r"(?<!\bBoot\b\s)\bStorage\b"],
     True),
    ("Network Interface / NIC",
     [r"Interface\s*\(?NIC\)?", r"\bNIC\b", r"\bInterface\b"],
     True),
    ("Baseboard Management",
     [r"Baseboard\s*management", r"BMC", r"IPMI"],
     True),
    ("RAID Controller",
     [r"(?:HW\s*)?Raid\s*(?:controller)?", r"Raid\s*controller"],
     True),
    ("Power Supply",
     [r"Power\s*(?:Supply)?(?!\s*Efficiency)"],
     True),
    ("Accessories",
     [r"Accessories"],
     True),
    ("OS / Virtualization Compliance",
     [r"Certification\s*/\s*Compliance\s*\(OS\)", r"OS\s*(?:Support|Compliance)"],
     True),
    ("General Features",
     [r"General\s*Features?\s*(?:for\s*Server)?", r"Feature\s*Support"],
     True),

    # Networking-specific
    ("Throughput / Switching Capacity",
     [r"(?:Switching|Forwarding)\s*Capacity", r"Throughput", r"Bandwidth"],
     True),
    ("Port Configuration",
     [r"(?:No\.?\s*of\s*)?Ports?\s*(?:Configuration)?", r"Fixed\s*\d+\s*-"],
     True),
    ("Firewall Throughput",
     [r"(?:NGFW|Firewall)\s*Throughput"],
     True),
    ("VPN / IPSec Throughput",
     [r"(?:VPN|IPSec)\s*Throughput"],
     True),
    ("Concurrent Sessions / Connections",
     [r"Concurrent\s*(?:Sessions|Connections|Users)"],
     True),
    ("Latency",
     [r"Latency"],
     True),
    ("Routing Protocols",
     [r"Routing\s*(?:Protocol)?", r"BGP", r"OSPF"],
     True),
    ("Management",
     [r"(?:Out-of-Band\s*)?Management(?!\s*Console)", r"SNMP"],
     True),
    ("High Availability",
     [r"High\s*Availability", r"\bHA\b"],
     True),
    ("Warranty",
     [r"Warranty"],
     True),
    ("Compliance / Standards",
     [r"Compliance", r"Standards?\s*(?:Compliance)?", r"Certification"],
     True),
    ("Power Consumption",
     [r"Power\s*Consumption", r"Max(?:imum)?\s*(?:Power|Watt)"],
     True),
]


# Noise lines to skip
NOISE_RE = re.compile(
    r"(^\s*\d+\s*\|\s*P\s*a\s*g\s*e"
    r"|Marked\s*/\s*Highlighted"
    r"|Cross\s*Reference"
    r"|Compliance\s*\(Yes/No\)"
    r"|Reference\s*of\s*Specification"
    r"|^\s*Description\s+Specification"
    r"|^\s*\f)",
    re.IGNORECASE | re.MULTILINE
)


class FieldExtractor:
    """Extracts structured fields from a raw element text block."""

    def extract(self, element: Dict) -> Dict[str, Any]:

        text = element["text"]
        text = NOISE_RE.sub("", text)
        text = re.sub(r"\f", "\n", text)

        record: Dict[str, Any] = {
            "sr_no": element["number"],
            "element_name": element["raw_name"],
            "category": _infer_category(element["raw_name"]),
        }

        extracted_fields = {}
        consumed_spans = []

        for output_key, aliases, _ in FIELD_DEFS:
            value, span = _extract_field(text, aliases)

            if value:
                extracted_fields[output_key] = value

                if span:
                    consumed_spans.append(span)

        record.update(extracted_fields)

        # Fallback: if very few fields found, add a raw summary
        if len(extracted_fields) < 2:
            record["Key Specifications"] = _summary_fallback(text)

        print("Extracting fields from element:", element["raw_name"])
        print("Raw text preview:", text[:500])

        print(text)
        return record


def _extract_field(text: str, aliases: List[str]) -> tuple:
    """
    Extract field value using label detection.
    """

    alias_pattern = "|".join(f"(?:{a})" for a in aliases)

    pattern = re.compile(
        rf"(?:^|\n)\s*(?:{alias_pattern})\s*[:\-]?\s*(.+?)(?=\n\s*[A-Za-z ]{{3,}}[:\-]|\Z)",
        re.IGNORECASE | re.DOTALL
    )

    m = pattern.search(text)

    if not m:
        return None, None

    val = m.group(1)

    # Clean text
    val = re.sub(r"\s{2,}", " ", val)
    val = re.sub(r"\n+", " | ", val)
    val = val.strip()

    if len(val) < 3:
        return None, None

    return val[:600], m.span()

def _summary_fallback(text: str) -> str:
    """Return first meaningful lines as a plain summary."""

    lines = []

    for line in text.split("\n"):

        line = line.strip()

        if (
            line
            and len(line) > 8
            and not re.match(r"^\d+\s*\|", line)
            and not re.match(
                r"^(Description|Specification|Marked|Cross|Compliance)", line, re.I
            )
        ):
            lines.append(line)

        if len(lines) >= 8:
            break

    return " | ".join(lines)[:600]


def _infer_category(name: str) -> str:
    """Infer a category label from the element name."""

    name_lower = name.lower()

    rules = [
        ("Servers", [r"server"]),
        ("Networking", [r"switch", r"router", r"load\s*bal", r"transceiver", r"sfp", r"qsfp", r"wan"]),
        ("Security", [r"firewall", r"ips", r"ids", r"vpn", r"aaa", r"data\s*diode", r"privileged"]),
        ("Management", [r"kvm", r"console", r"monitoring", r"management"]),
        ("Physical", [r"rack", r"vault", r"degausser", r"led\s*display", r"ipdu"]),
        ("Endpoints", [r"workstation", r"laptop", r"printer"]),
        ("Software", [r"dcim", r"ems", r"active\s*directory", r"software"]),
        ("Transceivers", [r"transceiver", r"sfp", r"qsfp"]),
    ]

    for category, patterns in rules:

        for p in patterns:

            if re.search(p, name_lower):
                return category

    return "Other"