import sqlite3, json
from pathlib import Path
from datetime import datetime

DB_PATH = Path(__file__).parent / "data" / "ai09.db"
DB_PATH.parent.mkdir(parents=True, exist_ok=True)

def conn():
    c=sqlite3.connect(DB_PATH)
    c.row_factory=sqlite3.Row
    return c

def init_db():
    with conn() as c:
        c.execute("""CREATE TABLE IF NOT EXISTS patients(
            patient_id TEXT PRIMARY KEY, display_name TEXT NOT NULL, dob TEXT, sex TEXT, notes TEXT, created_at TEXT)""")
        c.execute("""CREATE TABLE IF NOT EXISTS documents(
            id INTEGER PRIMARY KEY AUTOINCREMENT, patient_id TEXT, filename TEXT, doc_type TEXT, stored_path TEXT,
            extracted_text TEXT, structured_json TEXT, extraction_method TEXT, uploaded_at TEXT,
            FOREIGN KEY(patient_id) REFERENCES patients(patient_id))""")
        c.execute("""CREATE TABLE IF NOT EXISTS analyses(
            id INTEGER PRIMARY KEY AUTOINCREMENT, patient_id TEXT, findings_json TEXT, created_at TEXT)""")
        c.execute("""CREATE TABLE IF NOT EXISTS users(
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            full_name TEXT NOT NULL,
            email TEXT NOT NULL UNIQUE COLLATE NOCASE,
            password_hash TEXT NOT NULL,
            role TEXT NOT NULL DEFAULT 'Clinician',
            is_active INTEGER NOT NULL DEFAULT 1,
            created_at TEXT NOT NULL,
            last_login TEXT
        )""")
        c.execute("""CREATE TABLE IF NOT EXISTS audit_logs(
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_email TEXT NOT NULL,
            action TEXT NOT NULL,
            details TEXT,
            created_at TEXT NOT NULL
        )""")
        c.execute("""CREATE TABLE IF NOT EXISTS users(
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            full_name TEXT NOT NULL,
            email TEXT NOT NULL UNIQUE COLLATE NOCASE,
            password_hash TEXT NOT NULL,
            role TEXT NOT NULL DEFAULT 'Clinician',
            is_active INTEGER NOT NULL DEFAULT 1,
            created_at TEXT NOT NULL,
            last_login TEXT
        )""")
        c.execute("""CREATE TABLE IF NOT EXISTS audit_logs(
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_email TEXT NOT NULL,
            action TEXT NOT NULL,
            details TEXT,
            created_at TEXT NOT NULL
        )""")

def save_patient(pid,name,dob="",sex="",notes=""):
    with conn() as c:
        c.execute("INSERT INTO patients VALUES(?,?,?,?,?,?)",(pid,name,dob,sex,notes,datetime.now().isoformat(timespec="seconds")))

def get_patients():
    with conn() as c: return [dict(x) for x in c.execute("SELECT * FROM patients ORDER BY created_at DESC").fetchall()]

def get_patient(pid):
    with conn() as c:
        x=c.execute("SELECT * FROM patients WHERE patient_id=?",(pid,)).fetchone()
        return dict(x) if x else None

def save_document(pid,filename,doc_type,path,text,structured,method="text extraction"):
    with conn() as c:
        c.execute("""INSERT INTO documents(patient_id,filename,doc_type,stored_path,extracted_text,structured_json,extraction_method,uploaded_at)
        VALUES(?,?,?,?,?,?,?,?)""",(pid,filename,doc_type,path,text,json.dumps(structured),method,datetime.now().isoformat(timespec="seconds")))

def list_documents(patient_id=None):
    with conn() as c:
        if patient_id:
            rows=c.execute("SELECT * FROM documents WHERE patient_id=? ORDER BY uploaded_at DESC",(patient_id,)).fetchall()
        else: rows=c.execute("SELECT * FROM documents ORDER BY uploaded_at DESC").fetchall()
        return [dict(x) for x in rows]

def get_document(doc_id):
    with conn() as c:
        x=c.execute("SELECT * FROM documents WHERE id=?",(doc_id,)).fetchone()
        return dict(x) if x else None

def delete_document(doc_id):
    with conn() as c: c.execute("DELETE FROM documents WHERE id=?",(doc_id,))

def save_analysis(pid,findings):
    with conn() as c:
        c.execute("INSERT INTO analyses(patient_id,findings_json,created_at) VALUES(?,?,?)",(pid,json.dumps(findings),datetime.now().isoformat(timespec="seconds")))

def list_analyses(pid=None):
    with conn() as c:
        if pid: rows=c.execute("SELECT * FROM analyses WHERE patient_id=? ORDER BY created_at DESC",(pid,)).fetchall()
        else: rows=c.execute("SELECT * FROM analyses ORDER BY created_at DESC").fetchall()
        return [dict(x) for x in rows]


def count_users():
    with conn() as c:
        return c.execute("SELECT COUNT(*) FROM users").fetchone()[0]

def create_user(full_name, email, password_hash, role="Clinician"):
    with conn() as c:
        c.execute("INSERT INTO users(full_name,email,password_hash,role,is_active,created_at) VALUES(?,?,?,?,1,?)",
                  (full_name.strip(), email.strip().lower(), password_hash, role, datetime.now().isoformat(timespec="seconds")))

def get_user_by_email(email):
    with conn() as c:
        row=c.execute("SELECT * FROM users WHERE email=? COLLATE NOCASE", (email.strip(),)).fetchone()
        return dict(row) if row else None

def list_users():
    with conn() as c:
        return [dict(x) for x in c.execute("SELECT id,full_name,email,role,is_active,created_at,last_login FROM users ORDER BY created_at DESC").fetchall()]

def update_user_login(email):
    with conn() as c:
        c.execute("UPDATE users SET last_login=? WHERE email=? COLLATE NOCASE", (datetime.now().isoformat(timespec="seconds"), email))

def update_user_password(email, password_hash):
    with conn() as c:
        c.execute("UPDATE users SET password_hash=? WHERE email=? COLLATE NOCASE", (password_hash,email))

def set_user_active(user_id, active):
    with conn() as c:
        c.execute("UPDATE users SET is_active=? WHERE id=? AND role!='Admin'", (1 if active else 0,user_id))

def log_event(email, action, details=""):
    with conn() as c:
        c.execute("INSERT INTO audit_logs(user_email,action,details,created_at) VALUES(?,?,?,?)",
                  (email,action,details,datetime.now().isoformat(timespec="seconds")))

def list_audit_logs(limit=100):
    with conn() as c:
        return [dict(x) for x in c.execute("SELECT * FROM audit_logs ORDER BY created_at DESC LIMIT ?",(limit,)).fetchall()]


def count_users():
    with conn() as c:
        return c.execute("SELECT COUNT(*) FROM users").fetchone()[0]

def create_user(full_name, email, password_hash, role="Clinician"):
    with conn() as c:
        c.execute("INSERT INTO users(full_name,email,password_hash,role,is_active,created_at) VALUES(?,?,?,?,1,?)",
                  (full_name.strip(), email.strip().lower(), password_hash, role, datetime.now().isoformat(timespec="seconds")))

def get_user_by_email(email):
    with conn() as c:
        row=c.execute("SELECT * FROM users WHERE email=? COLLATE NOCASE", (email.strip(),)).fetchone()
        return dict(row) if row else None

def list_users():
    with conn() as c:
        return [dict(x) for x in c.execute("SELECT id,full_name,email,role,is_active,created_at,last_login FROM users ORDER BY created_at DESC").fetchall()]

def update_user_login(email):
    with conn() as c:
        c.execute("UPDATE users SET last_login=? WHERE email=? COLLATE NOCASE", (datetime.now().isoformat(timespec="seconds"), email))

def update_user_password(email, password_hash):
    with conn() as c:
        c.execute("UPDATE users SET password_hash=? WHERE email=? COLLATE NOCASE", (password_hash,email))

def set_user_active(user_id, active):
    with conn() as c:
        c.execute("UPDATE users SET is_active=? WHERE id=? AND role!='Admin'", (1 if active else 0,user_id))

def log_event(email, action, details=""):
    with conn() as c:
        c.execute("INSERT INTO audit_logs(user_email,action,details,created_at) VALUES(?,?,?,?)",
                  (email,action,details,datetime.now().isoformat(timespec="seconds")))

def list_audit_logs(limit=100):
    with conn() as c:
        return [dict(x) for x in c.execute("SELECT * FROM audit_logs ORDER BY created_at DESC LIMIT ?",(limit,)).fetchall()]
