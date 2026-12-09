"""Quick checks for the AI 09 synthetic demo extraction and review rules.
Run: py -m unittest test_analysis.py
"""
import unittest
from extractor import extract_structured
from analyzer import analyze_patient_records


class AI09EngineTests(unittest.TestCase):
    def setUp(self):
        self.documents = [
            ("prescription.txt", "prescription", "Date: 2026-11-20\nPatient ID: DEMO-1001\nPatient Name: Aarav Demo\nDiagnosis: Hypertension\nMedicine: ExampleMed 10 mg\nAllergy: Penicillin\nBlood Group: B+\n"),
            ("lab_report.txt", "laboratory", "Date: 2026-11-28\nPatient ID: DEMO-1001\nPatient Name: Aarav Demo\nBlood Group: B+\nTest: Hemoglobin 13.2 g/dL\n"),
            ("discharge_summary.txt", "discharge", "Date: 2026-10-15\nPatient ID: DEMO-1001\nPatient Name: Aarav Demo\nDiagnosis: Hypertension\nAllergy: No known allergies\nBlood Group: O+\n"),
            ("followup.txt", "clinical_note", "Date: 2026-11-30\nPatient ID: DEMO-1001\nPatient Name: Aarav Demo\nDiagnosis: Hypertension - under review\nMedicine: ExampleMed 10 mg\nAllergy: Not recorded\n"),
        ]
        self.records = [
            {"document": {"filename": name, "doc_type": kind, "extracted_text": text},
             "structured": extract_structured(text)}
            for name, kind, text in self.documents
        ]

    def test_extracts_blood_group(self):
        self.assertEqual(self.records[0]["structured"]["blood_group"], "B+")

    def test_preserves_not_recorded_allergy_state(self):
        self.assertEqual(self.records[3]["structured"]["allergy_status"], "not_recorded")

    def test_flags_blood_group_difference(self):
        findings = analyze_patient_records({"patient_id": "DEMO-1001"}, self.records)
        self.assertIn("REC-005", {item["rule_id"] for item in findings})

    def test_flags_explicit_allergy_status_disagreement(self):
        findings = analyze_patient_records({"patient_id": "DEMO-1001"}, self.records)
        self.assertIn("MED-003", {item["rule_id"] for item in findings})

    def test_not_recorded_is_not_treated_as_no_known_allergies(self):
        text_a = "Patient ID: X1\nAllergy: Penicillin\n"
        text_b = "Patient ID: X1\nAllergy: Not recorded\n"
        records = [
            {"document": {"filename": "a.txt", "doc_type": "other", "extracted_text": text_a}, "structured": extract_structured(text_a)},
            {"document": {"filename": "b.txt", "doc_type": "other", "extracted_text": text_b}, "structured": extract_structured(text_b)},
        ]
        findings = analyze_patient_records({"patient_id": "X1"}, records)
        self.assertNotIn("MED-003", {item["rule_id"] for item in findings})

    def test_flags_patient_id_mismatch(self):
        findings = analyze_patient_records({"patient_id": "DEMO-1001"}, self.records + [
            {"document": {"filename": "wrong_patient.txt", "doc_type": "other", "extracted_text": ""},
             "structured": {"patient_id": "DEMO-9999"}}
        ])
        self.assertIn("REC-004", {item["rule_id"] for item in findings})


if __name__ == "__main__":
    unittest.main(verbosity=2)
