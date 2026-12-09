"""Transparent heuristic screening rules for cross-document review.

Findings are review prompts, not diagnoses or clinical decisions.
"""
import re
from collections import defaultdict


def norm(value):
    return re.sub(r"[^a-z0-9]+", " ", str(value).lower()).strip()


def analyze_patient_records(patient, records):
    findings = []
    docs = []
    patient_id = str(patient.get("patient_id", ""))

    for item in records:
        document = item["document"]
        structured = item.get("structured", {})
        docs.append({
            "name": document.get("filename", "Unknown document"),
            "type": document.get("doc_type", "other"),
            "text": document.get("extracted_text", ""),
            "s": structured,
        })

    def add(rule, severity, title, explanation, evidence, next_step):
        findings.append({
            "rule_id": rule,
            "patient_id": patient_id,
            "severity": severity,
            "title": title,
            "explanation": explanation,
            "evidence": evidence,
            "next_step": next_step,
            "review_status": "Pending review",
        })

    if not docs:
        add("REC-001", "Low", "No medical documents linked",
            "No records are currently linked to this patient workspace.",
            ["Patient workspace contains no uploaded documents."],
            "Upload available records before reviewing.")
        return findings

    # Verify each extracted patient identifier against the selected workspace.
    for doc in docs:
        extracted_id = str(doc["s"].get("patient_id", "")).strip()
        if extracted_id and extracted_id.casefold() != patient_id.casefold():
            add("REC-004", "High", "Patient ID does not match workspace",
                f"The document contains patient ID '{extracted_id}', but it is linked to workspace '{patient_id}'. This may be a wrong-patient attachment or an extraction error.",
                [doc["name"], f"Extracted ID: {extracted_id}", f"Workspace ID: {patient_id}"],
                "Pause review of this document and verify patient identity and document ownership.")

    # Missing/unextracted fields are clearly distinguished from clinical conflicts.
    for doc in docs:
        structured = doc["s"]
        missing = []
        if not structured.get("date"):
            missing.append("document date")
        if not structured.get("patient_id"):
            missing.append("patient ID")
        if doc["type"] in {"prescription", "clinical_note"} and not structured.get("medicines"):
            missing.append("medicine details (if applicable)")
        if missing:
            add("REC-002", "Low", f"Missing or unextracted fields: {doc['name']}",
                "The parser did not find: " + ", ".join(missing) + ". The information may be absent or formatted in a way this prototype does not recognize.",
                [doc["name"]],
                "Check the original document and complete the record if appropriate.")

    # Blood group disagreement: flag for source verification, never select a winner.
    blood_groups = defaultdict(list)
    for doc in docs:
        value = str(doc["s"].get("blood_group", "")).strip().upper().replace(" ", "")
        if value:
            blood_groups[value].append(doc["name"])
    if len(blood_groups) > 1:
        evidence = [f"{group}: {', '.join(names)}" for group, names in blood_groups.items()]
        add("REC-005", "High", "Different blood group values across records",
            "The linked documents contain different extracted blood group values. The system cannot determine which value is correct.",
            evidence,
            "Verify against an authoritative laboratory or blood-bank record before relying on this information.")

    # Allergy status: 'not recorded' and 'unknown' are not equivalent to NKDA.
    allergy_positive = []
    explicit_no_allergy = []
    for doc in docs:
        status = doc["s"].get("allergy_status", "")
        if status == "allergy_recorded":
            allergy_positive.extend((value, doc["name"]) for value in doc["s"].get("allergies", []))
        elif status == "no_known_allergies":
            explicit_no_allergy.append(doc["name"])
    if allergy_positive and explicit_no_allergy:
        evidence = [f"Allergy recorded: {value} — {name}" for value, name in allergy_positive]
        evidence.extend(f"No known allergies recorded — {name}" for name in explicit_no_allergy)
        add("MED-003", "High", "Conflicting allergy status across records",
            "At least one document lists an allergy while another explicitly records no known allergies. This is a documentation discrepancy; the system cannot determine the patient's true allergy status.",
            evidence,
            "Verify the original records and confirm allergy history with the patient and responsible clinician before clinical use.")

    # Exact text overlap is only a possible match, not a drug interaction check.
    allergy_terms = allergy_positive
    medicine_terms = []
    for doc in docs:
        medicine_terms.extend((value, doc["name"]) for value in doc["s"].get("medicines", []))
    for allergy, allergy_doc in allergy_terms:
        allergy_norm = norm(allergy)
        for medicine, medicine_doc in medicine_terms:
            medicine_norm = norm(medicine)
            if allergy_norm and (allergy_norm == medicine_norm or allergy_norm in medicine_norm.split() or medicine_norm in allergy_norm.split()):
                add("MED-001", "High", "Possible allergy–medication name match",
                    f"The allergy entry '{allergy}' and medicine entry '{medicine}' appear to share text. This is only a text match and is not a validated allergy or interaction assessment.",
                    [f"Allergy record: {allergy_doc} ({allergy})", f"Medication record: {medicine_doc} ({medicine})"],
                    "Verify patient identity, allergy details and current medication with the responsible clinician.")

    # Repeated medicine strings may be legitimate ongoing prescriptions.
    medicine_map = defaultdict(list)
    for medicine, doc_name in medicine_terms:
        medicine_map[norm(medicine)].append((medicine, doc_name))
    for key, values in medicine_map.items():
        if key and len(values) > 1:
            add("MED-002", "Medium", "Repeated medicine entry",
                f"The medicine text '{values[0][0]}' appears {len(values)} times across the extracted records. This may be a continuation, duplicate entry or separate prescription.",
                [f"{medicine} — {doc_name}" for medicine, doc_name in values],
                "Compare dates, dose, route and active status with the original prescriptions; do not assume duplicate therapy.")

    # Different diagnosis text is a context-review item, not automatically a conflict.
    diagnosis_map = defaultdict(list)
    for doc in docs:
        for diagnosis in doc["s"].get("diagnoses", []):
            diagnosis_map[norm(diagnosis)].append((diagnosis, doc["name"], doc["s"].get("date", "date not extracted")))
    if len(diagnosis_map) > 1:
        values = [value for group in diagnosis_map.values() for value in group]
        add("REC-003", "Low", "Different diagnosis or assessment wording",
            "Different diagnosis or assessment text appears across records. These entries may reflect changes over time, different wording or separate assessments; they are not automatically contradictory.",
            [f"{diagnosis} — {name} ({date})" for diagnosis, name, date in values],
            "Review the dated original records and confirm the current assessment with the treating clinician.")

    # Same test label with different units requires contextual verification.
    tests = defaultdict(list)
    for doc in docs:
        for test in doc["s"].get("tests", []):
            match = re.match(r"(.+?)\s+[-:]?\s*[-+]?\d+(?:\.\d+)?\s*([A-Za-zµ/%0-9.]+)", test)
            if match:
                tests[norm(match.group(1))].append((test, match.group(2), doc["name"]))
    for test_name, values in tests.items():
        units = {value[1].casefold() for value in values}
        if test_name and len(units) > 1:
            add("LAB-001", "Medium", "Different units reported for a test",
                "The same extracted test label appears with different unit strings. Values should not be compared until the units and context are verified.",
                [f"{value} — {doc_name}" for value, unit, doc_name in values],
                "Verify analyte, units, reference intervals, specimen and dates before comparison.")

    return findings
