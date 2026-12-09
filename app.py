import streamlit as st
import pandas as pd
import plotly.express as px
from pathlib import Path
from datetime import datetime
import json
import re

from database import (init_db, save_document, list_documents, get_document, delete_document, get_patients, save_patient, get_patient, save_analysis, list_analyses, count_users, create_user, get_user_by_email, list_users, update_user_login, update_user_password, set_user_active, log_event, list_audit_logs)
from extractor import extract_document, extract_structured
from analyzer import analyze_patient_records
from reports import build_pdf_report
from auth import hash_password, verify_password, valid_email, password_issue

APP_DIR = Path(__file__).parent
UPLOAD_DIR = APP_DIR / "data" / "uploads"
REPORT_DIR = APP_DIR / "reports"
UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
REPORT_DIR.mkdir(parents=True, exist_ok=True)

st.set_page_config(page_title="CLINCHECK AI | Medical Record Intelligence", page_icon="✚", layout="wide", initial_sidebar_state="expanded")
init_db()

st.markdown("""
<style>
:root { --ink:#14243a; --muted:#62748a; --teal:#0d9488; }
.block-container { padding-top: 1.5rem; padding-bottom: 2rem; max-width: 1500px; }
[data-testid="stSidebar"] { background: #102238; }
[data-testid="stSidebar"] * { color: #eef6ff !important; }
.hero { background: linear-gradient(120deg,#102238,#155e75); color:white; padding:28px 30px; border-radius:18px; margin-bottom:22px; }
.hero h1 { color:white; margin:0; font-size:2.1rem; }
.hero p { color:#d8e9f2; margin:8px 0 0 0; }
.kpi { background:#f5f9fc; border:1px solid #e3edf4; padding:17px; border-radius:14px; }
.kpi-label { color:#61758a; font-size:.86rem; }
.kpi-value { color:#102238; font-size:1.8rem; font-weight:750; }
.section-title { color:#102238; font-weight:700; font-size:1.25rem; margin:10px 0; }
.small-muted { color:#64748b; font-size:.85rem; }
div[data-testid="stMetric"] { background:#f5f9fc; padding:14px; border-radius:12px; border:1px solid #e5edf3; }
</style>
""", unsafe_allow_html=True)

# ---------------- Secure sign-in and first-run administrator setup ----------------
if "auth_user" not in st.session_state:
    st.session_state.auth_user = None

if count_users() == 0:
    st.markdown("<div class='hero'><h1>Welcome to CLINCHECK AI</h1><p>Set up your secure workspace administrator account.</p></div>", unsafe_allow_html=True)
    st.info("First-time setup: create the administrator account. This account can manage users and access the workspace.")
    with st.form("initial_admin_setup"):
        admin_name = st.text_input("Administrator full name")
        admin_email = st.text_input("Administrator email")
        admin_password = st.text_input("Create administrator password", type="password")
        admin_confirm = st.text_input("Confirm password", type="password")
        setup = st.form_submit_button("Create administrator", type="primary", use_container_width=True)
    if setup:
        issue = password_issue(admin_password)
        if not admin_name.strip(): st.error("Enter the administrator name.")
        elif not valid_email(admin_email): st.error("Enter a valid email address.")
        elif issue: st.error(issue)
        elif admin_password != admin_confirm: st.error("Passwords do not match.")
        else:
            create_user(admin_name, admin_email, hash_password(admin_password), "Admin")
            log_event(admin_email.lower(), "Initial administrator created")
            st.success("Administrator created. Sign in to continue.")
            st.rerun()
    st.stop()

if not st.session_state.auth_user:
    st.markdown("<div class='hero'><h1>CLINCHECK AI</h1><p>Secure Medical Record Intelligence Workspace</p></div>", unsafe_allow_html=True)
    login_tab, signup_tab = st.tabs(["Sign in", "Create account"])
    with login_tab:
        st.subheader("Welcome back")
        with st.form("login_form"):
            login_email = st.text_input("Email address", key="login_email")
            login_password = st.text_input("Password", type="password", key="login_password")
            remember = st.checkbox("Keep me signed in for this browser session", value=True)
            login_submit = st.form_submit_button("Sign in", type="primary", use_container_width=True)
        if login_submit:
            user = get_user_by_email(login_email)
            if not user or not verify_password(login_password, user["password_hash"]):
                st.error("Email or password is incorrect.")
                if user: log_event(user["email"], "Failed sign-in")
            elif not user["is_active"]:
                st.error("This account is inactive. Contact your workspace administrator.")
            else:
                st.session_state.auth_user = {"id":user["id"],"full_name":user["full_name"],"email":user["email"],"role":user["role"]}
                update_user_login(user["email"])
                log_event(user["email"], "Signed in")
                st.rerun()
        st.caption("Forgot your password? Ask your workspace administrator to reset it. Email-based recovery is not configured in this prototype.")
    with signup_tab:
        st.subheader("Create your workspace account")
        with st.form("signup_form"):
            new_name = st.text_input("Full name", key="signup_name")
            new_email = st.text_input("Work email", key="signup_email")
            new_role = st.selectbox("Account type", ["Clinician", "Reviewer"])
            new_password = st.text_input("Create password", type="password", key="signup_password")
            confirm_password = st.text_input("Confirm password", type="password", key="signup_confirm")
            agree = st.checkbox("I understand this prototype must use synthetic or de-identified records.")
            signup_submit = st.form_submit_button("Create account", type="primary", use_container_width=True)
        if signup_submit:
            issue = password_issue(new_password)
            if not new_name.strip(): st.error("Enter your full name.")
            elif not valid_email(new_email): st.error("Enter a valid email address.")
            elif get_user_by_email(new_email): st.error("An account with this email already exists.")
            elif issue: st.error(issue)
            elif new_password != confirm_password: st.error("Passwords do not match.")
            elif not agree: st.error("Please confirm the prototype data-use notice.")
            else:
                create_user(new_name, new_email, hash_password(new_password), new_role)
                log_event(new_email.lower(), "Account created", new_role)
                st.success("Account created successfully. Switch to Sign in.")
    st.stop()

current_user = st.session_state.auth_user

with st.sidebar:
    st.markdown("# ✚ CLINCHECK AI")
    st.caption("Medical Record Intelligence Platform")
    st.divider()
    st.caption(f"Signed in as {current_user['full_name']}")
    st.caption(f"Role: {current_user['role']}")
    nav_items = ["Dashboard", "Patient Records", "Upload & Extract", "Record Comparison", "Conflict Analysis", "Medical Timeline", "Reports", "My Profile", "About & Contact"]
    if current_user["role"] == "Admin": nav_items.insert(-2, "User Management")
    page = st.radio("NAVIGATION", nav_items, label_visibility="visible")
    st.divider()
    if st.button("Sign out", use_container_width=True):
        log_event(current_user["email"], "Signed out")
        st.session_state.auth_user = None
        st.session_state.pop("latest_findings", None)
        st.rerun()
    st.caption("Prototype • Synthetic/de-identified data only")
    st.caption("Clinical decisions remain with qualified professionals.")

def hero(title, subtitle):
    st.markdown(f'<div class="hero"><h1>{title}</h1><p>{subtitle}</p></div>', unsafe_allow_html=True)

def load_patient_docs(patient_id):
    docs = list_documents(patient_id=patient_id)
    records = []
    for d in docs:
        structured = json.loads(d["structured_json"] or "{}")
        records.append({"document": d, "structured": structured})
    return records

def ensure_demo():
    if get_patients():
        return
    save_patient("DEMO-1001", "Aarav Demo", "1990-04-12", "Demo", "Synthetic example patient")
    samples = [
        ("DEMO-1001", "Prescription - Clinic A", "prescription", "Date: 2026-11-20\nPatient ID: DEMO-1001\nPatient Name: Aarav Demo\nDiagnosis: Hypertension\nMedicine: ExampleMed 10 mg\nMedicine: ExampleMed 10 mg\nAllergy: Penicillin\nBlood Group: B+\n"),
        ("DEMO-1001", "Laboratory Report - Clinic B", "laboratory", "Date: 2026-11-28\nPatient ID: DEMO-1001\nPatient Name: Aarav Demo\nTest: Hemoglobin 13.2 g/dL (reference: 12.0-16.0)\nTest: Sodium 140 mmol/L (reference: 135-145)\nBlood Group: B+\n"),
        ("DEMO-1001", "Discharge Summary - Hospital", "discharge", "Date: 2026-10-15\nPatient ID: DEMO-1001\nPatient Name: Aarav Demo\nDiagnosis: Hypertension\nAllergy: No known allergies\nBlood Group: O+\n"),
        ("DEMO-1001", "Follow-up Note", "clinical_note", "Date: 2026-11-30\nPatient ID: DEMO-1001\nPatient Name: Aarav Demo\nDiagnosis: Hypertension - under review\nMedicine: ExampleMed 10 mg\n")
    ]
    for pid, name, kind, content in samples:
        parsed = extract_structured(content)
        save_document(pid, name, kind, "SYNTHETIC DEMO", content, parsed)

ensure_demo()

if page == "Dashboard":
    hero("CLINCHECK AI", "Intelligent Medical Record Reconciliation & Clinical Data Integrity Platform")
    patients = get_patients()
    docs = list_documents()
    analyses = list_analyses()
    all_flags = []
    for p in patients:
        recs = load_patient_docs(p["patient_id"])
        all_flags.extend(analyze_patient_records(p, recs))
    c1,c2,c3,c4 = st.columns(4)
    c1.metric("Patients", len(patients))
    c2.metric("Documents processed", len(docs))
    c3.metric("Items requiring review", len(all_flags))
    c4.metric("Analysis runs", len(analyses))
    st.markdown("### Workspace overview")
    left,right = st.columns([1.25,1])
    with left:
        st.markdown("#### Recent medical documents")
        if docs:
            df = pd.DataFrame([{"Patient ID":d["patient_id"],"Document":d["filename"],"Type":d["doc_type"],"Uploaded":d["uploaded_at"]} for d in docs[:8]])
            st.dataframe(df, use_container_width=True, hide_index=True)
        else:
            st.info("No documents uploaded yet.")
    with right:
        st.markdown("#### Review queue")
        if all_flags:
            fdf = pd.DataFrame([{"Severity":x["severity"],"Finding":x["title"],"Patient":x["patient_id"]} for x in all_flags[:8]])
            st.dataframe(fdf, use_container_width=True, hide_index=True)
        else:
            st.success("No review items currently detected.")
    st.info("Start with the synthetic DEMO-1001 patient to explore the complete workflow. All sample names and clinical content are fictional.")

elif page == "Patient Records":
    hero("Patient Records", "Create patient workspaces and review their linked medical documents.")
    with st.expander("＋ Add a patient", expanded=False):
        with st.form("new_patient"):
            pid = st.text_input("Patient ID", placeholder="e.g. DEMO-1002")
            name = st.text_input("Display name")
            dob = st.text_input("Date of birth (YYYY-MM-DD)", placeholder="1995-01-20")
            sex = st.selectbox("Sex / gender field", ["Not specified","Female","Male","Other"])
            notes = st.text_area("Notes (avoid unnecessary sensitive details)")
            submitted = st.form_submit_button("Save patient")
            if submitted:
                if not pid.strip() or not name.strip():
                    st.error("Patient ID and display name are required.")
                elif get_patient(pid.strip()):
                    st.error("That Patient ID already exists.")
                else:
                    save_patient(pid.strip(), name.strip(), dob.strip(), sex, notes.strip())
                    st.success("Patient workspace created.")
                    st.rerun()
    patients = get_patients()
    if patients:
        selected = st.selectbox("Choose patient", [p["patient_id"] for p in patients], format_func=lambda x: f"{x} — {get_patient(x)['display_name']}")
        p = get_patient(selected)
        a,b,c = st.columns(3)
        a.metric("Patient ID", p["patient_id"])
        b.metric("Documents", len(list_documents(patient_id=selected)))
        c.metric("Created", p["created_at"][:10])
        st.markdown("#### Patient profile")
        st.write({"Display name":p["display_name"],"Date of birth":p["dob"] or "Not provided","Sex / gender field":p["sex"] or "Not specified","Notes":p["notes"] or "—"})
        st.markdown("#### Linked documents")
        docs = list_documents(patient_id=selected)
        if docs:
            st.dataframe(pd.DataFrame([{"Document":d["filename"],"Type":d["doc_type"],"Date uploaded":d["uploaded_at"]} for d in docs]), use_container_width=True, hide_index=True)
        else:
            st.info("No documents linked yet.")
    else:
        st.info("Create a patient to get started.")

elif page == "Upload & Extract":
    hero("Upload & Extract", "Add multiple records and extract searchable text and structured details.")
    patients = get_patients()
    if not patients:
        st.warning("Create a patient first.")
    else:
        patient_id = st.selectbox("Link documents to patient", [p["patient_id"] for p in patients], format_func=lambda x:f"{x} — {get_patient(x)['display_name']}")
        uploaded = st.file_uploader("Upload medical records", type=["pdf","txt","png","jpg","jpeg"], accept_multiple_files=True)
        doc_type = st.selectbox("Document category", ["prescription","laboratory","discharge","imaging","clinical_note","allergy_record","other"])
        if uploaded and st.button("Process uploaded documents", type="primary"):
            progress = st.progress(0)
            for i, file in enumerate(uploaded):
                raw = file.getvalue()
                if len(raw) > 10 * 1024 * 1024:
                    st.error(f"{file.name} exceeds the 10 MB per-file limit and was skipped.")
                    continue
                safe_name = re.sub(r"[^A-Za-z0-9._-]", "_", Path(file.name).name)
                saved_path = UPLOAD_DIR / f"{datetime.now().strftime('%Y%m%d%H%M%S%f')}_{safe_name}"
                saved_path.write_bytes(raw)
                text_content, method = extract_document(saved_path)
                structured = extract_structured(text_content)
                save_document(patient_id, file.name, doc_type, str(saved_path.relative_to(APP_DIR)), text_content, structured, method)
                progress.progress((i+1)/len(uploaded))
            st.success(f"Processed {len(uploaded)} document(s).")
            st.rerun()
        st.caption("Supported: searchable PDFs, text files and images. Image OCR requires Tesseract to be installed separately.")
        docs = list_documents(patient_id=patient_id)
        st.markdown("#### Existing documents")
        for d in docs:
            with st.expander(f"{d['filename']} · {d['doc_type']} · {d['uploaded_at']}"):
                st.caption(f"Extraction method: {d['extraction_method']}")
                st.text_area("Extracted text", d["extracted_text"], height=150, key=f"txt_{d['id']}")
                if st.button("Delete document", key=f"del_{d['id']}"):
                    delete_document(d["id"])
                    st.rerun()

elif page == "Record Comparison":
    hero("Cross-Record Comparison", "Compare extracted details across a patient's documents and trace each value to its source.")
    patients = get_patients()
    patient_id = st.selectbox("Select patient", [p["patient_id"] for p in patients], format_func=lambda x:f"{x} — {get_patient(x)['display_name']}", key="comparison_patient")
    records = load_patient_docs(patient_id)
    fields = [
        ("Patient ID", "patient_id"), ("Patient name", "patient_name"),
        ("Blood group", "blood_group"), ("Allergy status", "allergy_status"),
        ("Diagnoses", "diagnoses"), ("Medicines", "medicines"), ("Tests", "tests")
    ]
    comparison_rows = []
    for item in records:
        doc = item["document"]
        data = item["structured"]
        for label, key in fields:
            value = data.get(key)
            if isinstance(value, list):
                value = ", ".join(str(v) for v in value) if value else "Not extracted"
            elif value in (None, "", []):
                value = "Not extracted"
            comparison_rows.append({"Field": label, "Extracted value": str(value), "Source document": doc["filename"], "Document type": doc["doc_type"], "Record date": data.get("date") or "Not extracted"})
    if comparison_rows:
        compare_df = pd.DataFrame(comparison_rows)
        chosen_field = st.selectbox("Focus on a field", ["All fields"] + [x[0] for x in fields])
        if chosen_field != "All fields":
            compare_df = compare_df[compare_df["Field"] == chosen_field]
        st.dataframe(compare_df, use_container_width=True, hide_index=True)
        st.caption("Values are extracted from source documents. Different values are not automatically proof of a clinical error; verify each value against the original record.")
        st.download_button("Download comparison as CSV", compare_df.to_csv(index=False).encode("utf-8"), file_name=f"CLINCHECK_{patient_id}_record_comparison.csv", mime="text/csv")
    else:
        st.info("No documents are linked to this patient yet. Upload records to compare them.")

elif page == "Conflict Analysis":
    hero("Conflict Analysis", "Rule-based screening with transparent explanations and document-level evidence.")
    patients = get_patients()
    patient_id = st.selectbox("Select patient", [p["patient_id"] for p in patients], format_func=lambda x:f"{x} — {get_patient(x)['display_name']}")
    p = get_patient(patient_id)
    records = load_patient_docs(patient_id)
    if st.button("Run analysis", type="primary"):
        findings = analyze_patient_records(p, records)
        save_analysis(patient_id, findings)
        st.session_state["latest_findings"] = findings
        st.success(f"Analysis complete: {len(findings)} item(s) flagged for review.")
    findings = st.session_state.get("latest_findings")
    if findings is None:
        analyses = list_analyses(patient_id)
        if analyses:
            findings = json.loads(analyses[0]["findings_json"])
    if findings is not None:
        if not findings:
            st.success("No configured rule-based review flags were found. This does not establish that the record is complete or clinically safe.")
        for i,f in enumerate(findings):
            with st.container(border=True):
                color = {"High":"🔴","Medium":"🟠","Low":"🔵"}.get(f["severity"],"⚪")
                st.markdown(f"**{color} {f['severity']} · {f['title']}**")
                st.write(f["explanation"])
                st.caption("Evidence: " + " | ".join(f["evidence"]))
                st.caption("Suggested review: " + f["next_step"])
                st.caption("Rule ID: " + f["rule_id"])
    else:
        st.info("Run an analysis to generate explainable findings.")

elif page == "Medical Timeline":
    hero("Medical Timeline", "Review extracted medical events in date order.")
    patients = get_patients()
    patient_id = st.selectbox("Select patient", [p["patient_id"] for p in patients], format_func=lambda x:f"{x} — {get_patient(x)['display_name']}")
    docs = list_documents(patient_id=patient_id)
    rows=[]
    for d in docs:
        s=json.loads(d["structured_json"] or "{}")
        rows.append({"Date":s.get("date") or "Date not extracted","Document":d["filename"],"Type":d["doc_type"],"Diagnoses":", ".join(s.get("diagnoses",[])) or "—","Medicines":", ".join(s.get("medicines",[])) or "—","Allergies":", ".join(s.get("allergies",[])) or "—"})
    if rows:
        df=pd.DataFrame(rows)
        st.dataframe(df, use_container_width=True, hide_index=True)
        st.caption("Timeline is based on extracted document dates. Please verify dates against original records.")
    else:
        st.info("No documents available for this patient.")

elif page == "Reports":
    hero("Reports & Export", "Generate a downloadable summary of the selected patient's records and review flags.")
    patients = get_patients()
    patient_id = st.selectbox("Select patient", [p["patient_id"] for p in patients], format_func=lambda x:f"{x} — {get_patient(x)['display_name']}")
    p=get_patient(patient_id)
    records=load_patient_docs(patient_id)
    findings=analyze_patient_records(p, records)
    st.metric("Documents included",len(records))
    st.metric("Potential review items",len(findings))
    if st.button("Generate PDF report", type="primary"):
        pdf=build_pdf_report(p,records,findings)
        out=REPORT_DIR/f"CLINCHECK_Report_{patient_id}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.pdf"
        out.write_bytes(pdf)
        st.download_button("⬇ Download PDF report", data=pdf, file_name=out.name, mime="application/pdf")
    st.warning("Reports are prototype summaries, not medical advice or a substitute for clinician review.")



elif page == "My Profile":
    hero("My Profile", "Manage your account details and password.")
    st.write({"Name":current_user["full_name"],"Email":current_user["email"],"Role":current_user["role"]})
    st.markdown("### Change password")
    with st.form("change_password_form"):
        old_pw=st.text_input("Current password",type="password")
        new_pw=st.text_input("New password",type="password")
        confirm_pw=st.text_input("Confirm new password",type="password")
        change=st.form_submit_button("Update password",type="primary")
    if change:
        record=get_user_by_email(current_user["email"])
        issue=password_issue(new_pw)
        if not verify_password(old_pw,record["password_hash"]): st.error("Current password is incorrect.")
        elif issue: st.error(issue)
        elif new_pw != confirm_pw: st.error("New passwords do not match.")
        else:
            update_user_password(current_user["email"],hash_password(new_pw))
            log_event(current_user["email"],"Password changed")
            st.success("Password updated successfully.")

elif page == "User Management" and current_user["role"] == "Admin":
    hero("User Management", "Manage workspace accounts and review account activity.")
    users=list_users()
    st.metric("Registered accounts",len(users))
    if users:
        st.dataframe(pd.DataFrame(users),use_container_width=True,hide_index=True)
        st.markdown("### Account access")
        selectable=[u for u in users if u["role"] != "Admin"]
        if selectable:
            chosen=st.selectbox("Select account",selectable,format_func=lambda u:f"{u['full_name']} — {u['email']}")
            if chosen["is_active"]:
                if st.button("Deactivate selected account"):
                    set_user_active(chosen["id"],False); log_event(current_user["email"],"Deactivated account",chosen["email"]); st.rerun()
            else:
                if st.button("Reactivate selected account"):
                    set_user_active(chosen["id"],True); log_event(current_user["email"],"Reactivated account",chosen["email"]); st.rerun()
    st.markdown("### Recent audit activity")
    logs=list_audit_logs(100)
    if logs: st.dataframe(pd.DataFrame(logs),use_container_width=True,hide_index=True)
    else: st.info("No activity recorded yet.")
    st.caption("For this academic prototype, all clinician/reviewer accounts work in the same shared workspace. Per-patient access controls should be added before any real deployment.")

elif page == "About & Contact":
    hero("About CLINCHECK AI", "A clearer way to review, compare and understand fragmented medical records.")

    st.markdown("### About us")
    st.write(
        "CLINCHECK AI is an explainable medical-record analysis platform designed to help organize "
        "information spread across prescriptions, laboratory reports, discharge summaries and clinical notes. "
        "It extracts selected details, compares them across uploaded documents and highlights possible "
        "inconsistencies with references to the source records. The platform is designed to support "
        "structured human review—not to replace clinical judgement."
    )

    vision, mission = st.columns(2)
    with vision:
        with st.container(border=True):
            st.markdown("#### Our vision")
            st.write(
                "To contribute to a healthcare environment where medical information is easier to access, "
                "trace and review, helping care teams work with clearer and more consistent patient records."
            )
    with mission:
        with st.container(border=True):
            st.markdown("#### Our mission")
            st.write(
                "To transform scattered medical documents into organized, explainable information by "
                "extracting key details, comparing records and presenting possible conflicts with source evidence "
                "for qualified professionals to verify."
            )

    st.markdown("### Platform capabilities")
    feature_data = [
        ("Document intelligence", "Upload supported PDF, text and image records and extract searchable information."),
        ("Structured information extraction", "Identify selected details such as patient identifiers, dates, diagnoses, medicines, allergies, tests and blood groups."),
        ("Cross-record comparison", "Compare extracted values across documents and view the source document for each value."),
        ("Explainable conflict screening", "Highlight configured possible inconsistencies and show the evidence and suggested review step."),
        ("Medical timeline", "Arrange extracted record information by document date for a chronological overview."),
        ("Reports and export", "Generate a PDF review summary and export comparison data as CSV."),
    ]
    cols = st.columns(3)
    for idx, (name, description) in enumerate(feature_data):
        with cols[idx % 3]:
            with st.container(border=True):
                st.markdown(f"**{name}**")
                st.write(description)

    st.markdown("### Our approach")
    st.write(
        "CLINCHECK AI focuses on traceability and transparency. Extracted values remain linked to their "
        "source documents, and flagged differences are presented as review prompts rather than confirmed errors. "
        "The system does not decide which conflicting value is correct."
    )

    st.markdown("### Contact us")
    with st.container(border=True):
        st.markdown("**CLINCHECK AI Project Team**")
        st.write(
            "For project demonstrations, feedback or academic collaboration, please contact the CLINCHECK AI "
            "project team through your institution's official communication channel."
        )
        st.caption("An official team email address and phone number have not been provided, so no contact details are displayed here.")

    st.info(
        "Prototype notice: CLINCHECK AI uses rule-based extraction and screening. It is not a diagnostic, "
        "prescribing or emergency-care system. Findings may be incomplete or incorrect. Use synthetic or "
        "de-identified records for demonstrations, and ensure qualified healthcare professionals verify "
        "the original documents and make all clinical decisions."
    )
