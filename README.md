# CLINCHECK AI — Intelligent Medical Record Reconciliation & Clinical Data Integrity Platform

A hackathon prototype for organizing synthetic/de-identified patient records, extracting information, comparing details across documents, identifying possible record inconsistencies and generating evidence-linked review reports.

## Important safety boundary
This is a prototype, not a diagnostic or prescribing system. It uses transparent heuristic rules and may miss or incorrectly flag information. A flag is not a diagnosis; absence of a flag is not proof of safety. Qualified healthcare professionals must verify original records and make clinical decisions. Use only synthetic or de-identified data for demos and evaluation.

## Authentication and roles
- First run opens a setup screen to create the administrator account. No default password is hard-coded.
- Users can self-register as Clinician or Reviewer. Admin accounts are created only during first-run setup.
- Passwords are stored as salted PBKDF2-HMAC-SHA256 hashes (not plaintext).
- Login, logout, password changes, account activation/deactivation and basic audit events are supported.
- Admins can view users and audit activity. All clinician/reviewer accounts currently share the same demo workspace; this is not suitable for real patient data.
- Password recovery by email, MFA, encrypted storage, per-patient permissions and production deployment controls are not implemented.

## Features
- Professional About & Contact page with project overview, vision, mission and platform capabilities
- Hospital-style dashboard and patient workspaces
- Upload multiple PDF, TXT and image records
- PDF text extraction using PyMuPDF
- Optional image OCR using Tesseract
- Structured extraction of dates, patient IDs, diagnoses, medicines, allergies and tests
- Review flags for missing/unextracted fields, patient ID mismatch, possible allergy/medicine text matches, repeated medicine entries, differing diagnosis text and inconsistent test units
- Cross-record comparison table with source document, record date and CSV export
- Evidence and source document shown for each flag
- Separate allergy states: allergy recorded, no known allergies, not recorded and unknown
- Blood group extraction and cross-document discrepancy screening
- Patient record timeline
- PDF report export
- SQLite persistence
- Synthetic demo patient and sample records

## Requirements
- Python 3.10 or newer recommended
- Windows, macOS or Linux

## Run on Windows
1. Extract the ZIP.
2. Open the extracted `CLINCHECK_AI` folder in VS Code.
3. Open Terminal in that folder.
4. Create a virtual environment:

   `py -m venv .venv`

5. If PowerShell blocks script activation, run `Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass` in the current terminal.
6. Activate the environment with `.\.venv\Scripts\Activate.ps1`.
7. Install packages with `py -m pip install -r requirements.txt`.
8. Run the engine tests with `py -m unittest test_analysis.py`.
9. Start the application:

   `streamlit run app.py`

10. Open the local URL printed in the terminal (usually `http://localhost:8501`).
11. On first launch, create your administrator account on the setup screen. Choose a strong password and keep it private.
12. After setup, use **Create account** to register Clinician or Reviewer users, then sign in.

## Security and clinical-use notice
This is an academic prototype. Use synthetic or properly de-identified records only. Do not enter real patient data. The app does not provide diagnoses or treatment recommendations. Before any real-world use, it needs a security review, HTTPS deployment, encrypted data/storage and backups, per-patient authorization, secure password recovery, MFA, retention policies and applicable legal/regulatory review.

## Run on macOS/Linux
```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
streamlit run app.py
```

## OCR setup (optional)
PDFs with selectable text and TXT files work without OCR. To read scanned PDFs or images, install the Tesseract OCR application for your operating system, ensure the `tesseract` command is available, then install Python dependencies from requirements. The app currently runs OCR on uploaded image files; scanned-PDF OCR can be added as a next development enhancement.

## Demo walkthrough
1. Open Dashboard.
2. Go to Conflict Analysis and select `DEMO-1001`.
3. Click Run analysis.
4. Review the finding explanations and source evidence.
5. Open Medical Timeline.
6. Open Reports and generate a PDF.
7. Upload additional synthetic TXT/PDF records and repeat.

## Project structure
```text
CLINCHECK_AI/
├── app.py
├── analyzer.py
├── database.py
├── extractor.py
├── reports.py
├── test_analysis.py
├── requirements.txt
├── README.md
├── data/
│   ├── ai09.db              # created automatically on first run
│   ├── uploads/
│   └── sample_records/
└── reports/
```

## Notes for the team
- Keep source documents linked to every extracted field and finding.
- Add clinician-reviewed, versioned reference data before attempting any medication-interaction feature.
- Do not hard-code clinical reference ranges. Prefer the reference interval printed by the source lab report, and verify it manually.
- Add audit logs, access control, encryption and retention policies before any real-world deployment.
