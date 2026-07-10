import sqlite3
import json
import os
from datetime import datetime

DATABASE_PATH = os.path.join(os.path.dirname(__file__), "data", "screener.db")

from datetime import datetime, timedelta

def get_db_connection():
    os.makedirs(os.path.dirname(DATABASE_PATH), exist_ok=True)
    conn = sqlite3.connect(DATABASE_PATH)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    conn = get_db_connection()
    cursor = conn.cursor()
    
    # 0. Jobs table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS jobs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL,
            raw_description TEXT,
            requirements TEXT, -- JSON serialized JobRequirements
            created_at TEXT NOT NULL
        )
    """)
    
    # 1. Candidates table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS candidates (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT,
            resume_text TEXT NOT NULL,
            status TEXT NOT NULL DEFAULT 'pending_extraction',
            years_experience REAL,
            skills TEXT, -- JSON serialized list
            education TEXT,
            red_flags TEXT, -- JSON serialized list
            score INTEGER,
            confidence INTEGER,
            reasoning TEXT,
            email_draft TEXT,
            scheduled_slot TEXT,
            interview_questions TEXT, -- JSON serialized dict
            anonymized_resume TEXT,
            audit_is_biased INTEGER DEFAULT 0,
            audit_bias_detected TEXT,
            audit_adjusted_score INTEGER,
            job_id INTEGER,
            created_at TEXT NOT NULL,
            updated_at TEXT NOT NULL
        )
    """)
    
    # Run migrations if table exists but doesn't have the new columns
    migration_columns = [
        ("interview_questions", "TEXT"),
        ("anonymized_resume", "TEXT"),
        ("audit_is_biased", "INTEGER DEFAULT 0"),
        ("audit_bias_detected", "TEXT"),
        ("audit_adjusted_score", "INTEGER"),
        ("job_id", "INTEGER")
    ]
    for col_name, col_type in migration_columns:
        try:
            cursor.execute(f"ALTER TABLE candidates ADD COLUMN {col_name} {col_type}")
        except sqlite3.OperationalError:
            pass  # Column already exists
            
    # 2. Decision logs table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS decision_logs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            candidate_id INTEGER,
            agent_name TEXT NOT NULL,
            prompt TEXT NOT NULL,
            response TEXT,
            error TEXT,
            created_at TEXT NOT NULL,
            FOREIGN KEY(candidate_id) REFERENCES candidates(id)
        )
    """)
    
    # 3. Calendar slots table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS calendar_slots (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            slot_time TEXT UNIQUE NOT NULL,
            is_available INTEGER NOT NULL DEFAULT 1,
            candidate_id INTEGER,
            candidate_name TEXT,
            FOREIGN KEY(candidate_id) REFERENCES candidates(id)
        )
    """)
    
    # 4. Candidate inquiries table (Q&A portal)
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS candidate_inquiries (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            candidate_id INTEGER,
            question TEXT NOT NULL,
            answer TEXT NOT NULL,
            created_at TEXT NOT NULL,
            FOREIGN KEY(candidate_id) REFERENCES candidates(id)
        )
    """)
    
    conn.commit()
    conn.close()
    
    # Seed calendar slots if they don't exist
    seed_calendar_slots()
    
    # Seed default Backend Engineer job if empty
    seed_default_job()

def seed_calendar_slots():
    conn = get_db_connection()
    cursor = conn.cursor()
    
    # Check if slots are already seeded
    cursor.execute("SELECT COUNT(*) FROM calendar_slots")
    count = cursor.fetchone()[0]
    
    if count == 0:
        # Generate slots for the next 5 working days starting from tomorrow
        default_slots = []
        current_date = datetime.now()
        target_date = current_date + timedelta(days=1)
        
        days_generated = 0
        while days_generated < 5:
            # 0=Monday, ..., 4=Friday, 5=Saturday, 6=Sunday
            if target_date.weekday() < 5:
                day = target_date.day
                if 11 <= day <= 13:
                    suffix = "th"
                else:
                    suffix = {1: "st", 2: "nd", 3: "rd"}.get(day % 10, "th")
                    
                formatted_day = f"{target_date.strftime('%A, %B')} {day}{suffix}"
                
                default_slots.append(f"{formatted_day}, 10:00 AM - 10:30 AM")
                default_slots.append(f"{formatted_day}, 2:00 PM - 2:30 PM")
                days_generated += 1
                
            target_date += timedelta(days=1)

        for slot in default_slots:
            try:
                cursor.execute(
                    "INSERT INTO calendar_slots (slot_time, is_available) VALUES (?, 1)",
                    (slot,)
                )
            except sqlite3.IntegrityError:
                pass
        conn.commit()
    conn.close()

# Candidate helper functions
def add_candidate(resume_text, name=None, job_id=1):
    conn = get_db_connection()
    cursor = conn.cursor()
    now = datetime.now().isoformat()
    cursor.execute(
        """
        INSERT INTO candidates (name, resume_text, status, job_id, created_at, updated_at)
        VALUES (?, ?, 'pending_extraction', ?, ?, ?)
        """,
        (name, resume_text, job_id, now, now)
    )
    candidate_id = cursor.lastrowid
    conn.commit()
    conn.close()
    return candidate_id

def update_candidate_extraction(candidate_id, name, years_experience, skills, education, red_flags, status='extracted'):
    conn = get_db_connection()
    cursor = conn.cursor()
    now = datetime.now().isoformat()
    skills_json = json.dumps(skills) if isinstance(skills, list) else skills
    red_flags_json = json.dumps(red_flags) if isinstance(red_flags, list) else red_flags
    
    cursor.execute(
        """
        UPDATE candidates
        SET name = ?, years_experience = ?, skills = ?, education = ?, red_flags = ?, status = ?, updated_at = ?
        WHERE id = ?
        """,
        (name, years_experience, skills_json, education, red_flags_json, status, now, candidate_id)
    )
    conn.commit()
    conn.close()

def update_candidate_scoring(candidate_id, score, confidence, reasoning, status):
    conn = get_db_connection()
    cursor = conn.cursor()
    now = datetime.now().isoformat()
    cursor.execute(
        """
        UPDATE candidates
        SET score = ?, confidence = ?, reasoning = ?, status = ?, updated_at = ?
        WHERE id = ?
        """,
        (score, confidence, reasoning, status, now, candidate_id)
    )
    conn.commit()
    conn.close()

def update_candidate_status(candidate_id, status):
    conn = get_db_connection()
    cursor = conn.cursor()
    now = datetime.now().isoformat()
    cursor.execute(
        """
        UPDATE candidates
        SET status = ?, updated_at = ?
        WHERE id = ?
        """,
        (status, now, candidate_id)
    )
    conn.commit()
    conn.close()

def update_candidate_email_draft(candidate_id, email_draft):
    conn = get_db_connection()
    cursor = conn.cursor()
    now = datetime.now().isoformat()
    cursor.execute(
        """
        UPDATE candidates
        SET email_draft = ?, updated_at = ?
        WHERE id = ?
        """,
        (email_draft, now, candidate_id)
    )
    conn.commit()
    conn.close()

def update_candidate_questions(candidate_id, interview_questions):
    conn = get_db_connection()
    cursor = conn.cursor()
    now = datetime.now().isoformat()
    questions_json = json.dumps(interview_questions) if not isinstance(interview_questions, str) else interview_questions
    cursor.execute(
        """
        UPDATE candidates
        SET interview_questions = ?, updated_at = ?
        WHERE id = ?
        """,
        (questions_json, now, candidate_id)
    )
    conn.commit()
    conn.close()

def update_candidate_anonymized_resume(candidate_id, anonymized_text):
    conn = get_db_connection()
    cursor = conn.cursor()
    now = datetime.now().isoformat()
    cursor.execute(
        """
        UPDATE candidates
        SET anonymized_resume = ?, updated_at = ?
        WHERE id = ?
        """,
        (anonymized_text, now, candidate_id)
    )
    conn.commit()
    conn.close()

def update_candidate_audit(candidate_id, is_biased, bias_detected, adjusted_score):
    conn = get_db_connection()
    cursor = conn.cursor()
    now = datetime.now().isoformat()
    cursor.execute(
        """
        UPDATE candidates
        SET audit_is_biased = ?, audit_bias_detected = ?, audit_adjusted_score = ?, updated_at = ?
        WHERE id = ?
        """,
        (1 if is_biased else 0, bias_detected, adjusted_score, now, candidate_id)
    )
    conn.commit()
    conn.close()

def add_candidate_inquiry(candidate_id, question, answer):
    conn = get_db_connection()
    cursor = conn.cursor()
    now = datetime.now().isoformat()
    cursor.execute(
        """
        INSERT INTO candidate_inquiries (candidate_id, question, answer, created_at)
        VALUES (?, ?, ?, ?)
        """,
        (candidate_id, question, answer, now)
    )
    conn.commit()
    conn.close()

def get_candidate_inquiries(candidate_id):
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM candidate_inquiries WHERE candidate_id = ? ORDER BY created_at ASC", (candidate_id,))
    rows = cursor.fetchall()
    conn.close()
    return [dict(row) for row in rows]

def get_candidate(candidate_id):
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("""
        SELECT c.*, j.title as job_title 
        FROM candidates c
        LEFT JOIN jobs j ON c.job_id = j.id
        WHERE c.id = ?
    """, (candidate_id,))
    row = cursor.fetchone()
    conn.close()
    if row:
        data = dict(row)
        # Deserialize JSON strings
        try:
            data['skills'] = json.loads(data['skills']) if data['skills'] else []
        except Exception:
            data['skills'] = []
        try:
            data['red_flags'] = json.loads(data['red_flags']) if data['red_flags'] else []
        except Exception:
            data['red_flags'] = []
        try:
            data['interview_questions'] = json.loads(data['interview_questions']) if data['interview_questions'] else {}
        except Exception:
            data['interview_questions'] = {}
        return data
    return None

def get_all_candidates():
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("""
        SELECT c.*, j.title as job_title 
        FROM candidates c
        LEFT JOIN jobs j ON c.job_id = j.id
        ORDER BY c.created_at DESC
    """)
    rows = cursor.fetchall()
    conn.close()
    candidates = []
    for row in rows:
        data = dict(row)
        try:
            data['skills'] = json.loads(data['skills']) if data['skills'] else []
        except Exception:
            data['skills'] = []
        try:
            data['red_flags'] = json.loads(data['red_flags']) if data['red_flags'] else []
        except Exception:
            data['red_flags'] = []
        try:
            data['interview_questions'] = json.loads(data['interview_questions']) if data['interview_questions'] else {}
        except Exception:
            data['interview_questions'] = {}
        candidates.append(data)
    return candidates

# Logging helper functions
def log_decision(candidate_id, agent_name, prompt, response, error=None):
    conn = get_db_connection()
    cursor = conn.cursor()
    now = datetime.now().isoformat()
    cursor.execute(
        """
        INSERT INTO decision_logs (candidate_id, agent_name, prompt, response, error, created_at)
        VALUES (?, ?, ?, ?, ?, ?)
        """,
        (candidate_id, agent_name, prompt, response, error, now)
    )
    conn.commit()
    conn.close()

def get_decision_logs(candidate_id=None):
    conn = get_db_connection()
    cursor = conn.cursor()
    if candidate_id:
        cursor.execute("SELECT * FROM decision_logs WHERE candidate_id = ? ORDER BY created_at DESC", (candidate_id,))
    else:
        cursor.execute("SELECT * FROM decision_logs ORDER BY created_at DESC")
    rows = cursor.fetchall()
    conn.close()
    return [dict(row) for row in rows]

# Calendar helper functions
def get_available_slots():
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM calendar_slots WHERE is_available = 1 ORDER BY id ASC")
    rows = cursor.fetchall()
    conn.close()
    return [dict(row) for row in rows]

def book_interview_slot(candidate_id, slot_time):
    conn = get_db_connection()
    cursor = conn.cursor()
    
    # Get candidate name
    cursor.execute("SELECT name FROM candidates WHERE id = ?", (candidate_id,))
    row = cursor.fetchone()
    candidate_name = row['name'] if row else f"Candidate #{candidate_id}"
    
    now = datetime.now().isoformat()
    
    # 1. Update slot to be unavailable
    cursor.execute(
        """
        UPDATE calendar_slots
        SET is_available = 0, candidate_id = ?, candidate_name = ?
        WHERE slot_time = ?
        """,
        (candidate_id, candidate_name, slot_time)
    )
    
    # 2. Update candidate with scheduled slot and status
    cursor.execute(
        """
        UPDATE candidates
        SET scheduled_slot = ?, status = 'scheduled', updated_at = ?
        WHERE id = ?
        """,
        (slot_time, now, candidate_id)
    )
    
    conn.commit()
    conn.close()

def reset_database():
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("DROP TABLE IF EXISTS candidates")
    cursor.execute("DROP TABLE IF EXISTS decision_logs")
    cursor.execute("DROP TABLE IF EXISTS calendar_slots")
    cursor.execute("DROP TABLE IF EXISTS candidate_inquiries")
    cursor.execute("DROP TABLE IF EXISTS jobs")
    conn.commit()
    conn.close()
    init_db()

def seed_default_job():
    conn = get_db_connection()
    cursor = conn.cursor()
    
    cursor.execute("SELECT COUNT(*) FROM jobs")
    count = cursor.fetchone()[0]
    
    if count == 0:
        default_requirements = {
            "role_name": "Backend Engineer",
            "min_years_experience": 3,
            "required_skills": ["Python", "Redis", "RabbitMQ", "Celery", "Kafka", "distributed systems"],
            "required_education": "BS in Computer Science or equivalent"
        }
        now = datetime.now().isoformat()
        cursor.execute(
            "INSERT INTO jobs (id, title, raw_description, requirements, created_at) VALUES (?, ?, ?, ?, ?)",
            (
                1,
                "Backend Engineer",
                "Backend Engineer, 3+ yrs, Python, distributed systems (Redis, Kafka, Celery, etc.)",
                json.dumps(default_requirements),
                now
            )
        )
        conn.commit()
        
        # Migrate any existing candidates to job_id = 1
        cursor.execute("UPDATE candidates SET job_id = 1 WHERE job_id IS NULL")
        conn.commit()
        
    conn.close()

def add_job(title: str, raw_description: str, requirements_json_str: str) -> int:
    conn = get_db_connection()
    cursor = conn.cursor()
    now = datetime.now().isoformat()
    cursor.execute(
        "INSERT INTO jobs (title, raw_description, requirements, created_at) VALUES (?, ?, ?, ?)",
        (title, raw_description, requirements_json_str, now)
    )
    job_id = cursor.lastrowid
    conn.commit()
    conn.close()
    return job_id

def get_job(job_id: int) -> dict | None:
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM jobs WHERE id = ?", (job_id,))
    row = cursor.fetchone()
    conn.close()
    if row:
        res = dict(row)
        res["requirements"] = json.loads(res["requirements"]) if res["requirements"] else {}
        return res
    return None

def get_all_jobs() -> list:
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM jobs ORDER BY id ASC")
    rows = cursor.fetchall()
    conn.close()
    res = []
    for r in rows:
        d = dict(r)
        d["requirements"] = json.loads(d["requirements"]) if d["requirements"] else {}
        res.append(d)
    return res

# Initialize database on import
init_db()
