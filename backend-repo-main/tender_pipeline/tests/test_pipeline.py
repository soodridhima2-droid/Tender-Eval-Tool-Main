"""
tests/test_pipeline.py
──────────────────────
Unit tests for each pipeline stage.

Run with:
    python -m pytest tests/ -v
  or simply:
    python tests/test_pipeline.py
"""

import sys
import os
import json
import unittest
from pathlib import Path

# Add parent dir to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from parser.section_detector import SectionDetector
from parser.element_splitter import ElementSplitter
from parser.field_extractor import FieldExtractor


# ── Sample fixtures ────────────────────────────────────────────────────────────

SAMPLE_SECTION_TEXT = """
Section V: Technical Specifications
       Technical Specification

1.   Server (Category-1)

Description    Specification
Physical
dimension      Maximum up to 2U Rack Mountable
Processor      2 Quantity (Dual socket) x Intel Xeon Gold scalable series 2nd/3rd Gen,
               24+ cores (2.8+ GHz base frequency, Cache Size 30+ MB)
Memory         Total 1 TB RAM, DDR4 2933+ MHz ECC REG DIMM
Boot Storage   Boot Storage subsystem with HW RAID 1 having 2 nos x Enterprise SAS SSD
Storage        12+ nos x 18+ TB Enterprise Drives, SAS 12+ Gb/s, 7200+ RPM
Interface      2x 1G Copper, 2x10G Fiber SFP+
(NIC)
Baseboard
management     Baseboard management console with dedicated RJ45 interface (IPMI)
HW Raid
controller     RAID 0,1,5,6,10, 50, 60, 4+ GB cache, battery backed
Power Supply   Redundant, maximum consumable 1200 W
Accessories    Rails kit for rack mounting, power cables
General
Features       Certification: Windows, Red Hat Linux, SUSE Linux, Ubuntu

2.   DR Spine Switch

Description    Specification
Physical       1U Rack Mountable
Throughput     6.4 Tbps switching capacity
Ports          32x 100GE QSFP28 ports
Management     SNMP v1/v2/v3, REST API, CLI

"""

SAMPLE_FULL_TEXT = """
Some preamble text here.

Section V: Technical Specifications
       Technical Specification

1.   Server (Category-1)

Physical dimension Maximum up to 2U Rack Mountable
Processor      2 Quantity Intel Xeon Gold 24+ cores

2.   DR Spine Switch

Throughput     6.4 Tbps switching capacity

Section VI: Qualification Criteria
This marks the end of tech specs.
"""


class TestSectionDetector(unittest.TestCase):

    def test_detects_section_v(self):
        detector = SectionDetector(SAMPLE_FULL_TEXT)
        section_text, info = detector.detect()
        self.assertIsNotNone(section_text)
        self.assertIn("Technical Specification", info["section_title"])

    def test_section_ends_before_qualification(self):
        detector = SectionDetector(SAMPLE_FULL_TEXT)
        section_text, info = detector.detect()
        self.assertNotIn("Qualification Criteria", section_text)

    def test_no_section_returns_none(self):
        detector = SectionDetector("This document has no technical specs section.")
        section_text, info = detector.detect()
        self.assertIsNone(section_text)

    def test_char_count_in_info(self):
        detector = SectionDetector(SAMPLE_FULL_TEXT)
        section_text, info = detector.detect()
        self.assertEqual(info["char_count"], len(section_text))


class TestElementSplitter(unittest.TestCase):

    def test_splits_into_correct_count(self):
        splitter = ElementSplitter(SAMPLE_SECTION_TEXT)
        elements = splitter.split()
        self.assertEqual(len(elements), 2)

    def test_element_names_correct(self):
        splitter = ElementSplitter(SAMPLE_SECTION_TEXT)
        elements = splitter.split()
        self.assertIn("Server", elements[0]["raw_name"])
        self.assertIn("Spine Switch", elements[1]["raw_name"])

    def test_element_numbers(self):
        splitter = ElementSplitter(SAMPLE_SECTION_TEXT)
        elements = splitter.split()
        self.assertEqual(elements[0]["number"], "1")
        self.assertEqual(elements[1]["number"], "2")

    def test_empty_text_returns_empty_list(self):
        splitter = ElementSplitter("")
        self.assertEqual(splitter.split(), [])


class TestFieldExtractor(unittest.TestCase):

    def setUp(self):
        self.extractor = FieldExtractor()
        splitter = ElementSplitter(SAMPLE_SECTION_TEXT)
        self.elements = splitter.split()

    def test_server_has_processor(self):
        rec = self.extractor.extract(self.elements[0])
        self.assertIn("Processor / CPU", rec)
        self.assertIn("Xeon", rec["Processor / CPU"])

    def test_server_has_memory(self):
        rec = self.extractor.extract(self.elements[0])
        self.assertIn("Memory / RAM", rec)
        self.assertIn("1 TB", rec["Memory / RAM"])

    def test_server_has_storage(self):
        rec = self.extractor.extract(self.elements[0])
        self.assertTrue(
            "Boot Storage" in rec or "Data Storage" in rec,
            "Expected at least one storage field"
        )

    def test_category_inferred_correctly(self):
        server_rec = self.extractor.extract(self.elements[0])
        switch_rec = self.extractor.extract(self.elements[1])
        self.assertEqual(server_rec["category"], "Servers")
        self.assertEqual(switch_rec["category"], "Networking")

    def test_element_name_preserved(self):
        rec = self.extractor.extract(self.elements[0])
        self.assertIn("Server", rec["element_name"])

    def test_switch_has_throughput(self):
        rec = self.extractor.extract(self.elements[1])
        self.assertIn("Throughput / Switching Capacity", rec)


class TestCategoryInference(unittest.TestCase):
    def setUp(self):
        self.extractor = FieldExtractor()

    def _make_element(self, name):
        return {"number": "1", "raw_name": name, "text": f"1. {name}\nSome spec here.", "has_subelements": False}

    def test_firewall_is_security(self):
        rec = self.extractor.extract(self._make_element("Internet Firewall with IPS"))
        self.assertEqual(rec["category"], "Security")

    def test_kvm_is_management(self):
        rec = self.extractor.extract(self._make_element("KVM Console"))
        self.assertEqual(rec["category"], "Management")

    def test_rack_is_physical(self):
        rec = self.extractor.extract(self._make_element("Smart Rack"))
        self.assertEqual(rec["category"], "Physical")

    def test_workstation_is_endpoint(self):
        rec = self.extractor.extract(self._make_element("Heavy-duty Workstation"))
        self.assertEqual(rec["category"], "Endpoints")


if __name__ == "__main__":
    loader = unittest.TestLoader()
    suite = loader.discover(str(Path(__file__).parent))
    runner = unittest.TextTestRunner(verbosity=2)
    result = runner.run(suite)
    sys.exit(0 if result.wasSuccessful() else 1)
