import mysql.connector
import json
import os
from typing import List, Dict

DB_CONFIG = {
    "host": os.getenv("DB_HOST", "localhost"),
    "user": os.getenv("DB_USER", "root"),
    "password": os.getenv("DB_PASSWORD", ""),
    "database": os.getenv("DB_NAME", "talentscout")
}

def init_db():
    # Connect without specifying database to create DB
    conn = mysql.connector.connect(
        host=DB_CONFIG["host"],
        user=DB_CONFIG["user"],
        password=DB_CONFIG["password"]
    )
    cur = conn.cursor()
    cur.execute(f"CREATE DATABASE IF NOT EXISTS {DB_CONFIG['database']}")
    conn.commit()
    cur.close()
    conn.close()

    # Connect to DB and create table
    conn = mysql.connector.connect(**DB_CONFIG)
    cur = conn.cursor()
    cur.execute("""
    CREATE TABLE IF NOT EXISTS candidates (
        id INT AUTO_INCREMENT PRIMARY KEY,
        full_name VARCHAR(255),
        email VARCHAR(255),
        phone VARCHAR(50),
        years_experience FLOAT,
        desired_positions JSON,
        location VARCHAR(255),
        tech_stack JSON,
        lang VARCHAR(50)
    )
    """)
    conn.commit()
    cur.close()
    conn.close()

def add_candidate(candidate: Dict):
    conn = mysql.connector.connect(**DB_CONFIG)
    cur = conn.cursor()
    query = """
    INSERT INTO candidates (
        full_name, email, phone, years_experience,
        desired_positions, location, tech_stack, lang
    ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
    """
    cur.execute(query, (
        candidate.get("full_name"),
        candidate.get("email"),
        candidate.get("phone"),
        candidate.get("years_experience"),
        json.dumps(candidate.get("desired_positions", [])),
        candidate.get("location"),
        json.dumps(candidate.get("tech_stack", [])),
        candidate.get("lang", "English"),
    ))
    conn.commit()
    cur.close()
    conn.close()

def get_all_candidates() -> List[Dict]:
    conn = mysql.connector.connect(**DB_CONFIG)
    cur = conn.cursor()
    cur.execute("SELECT * FROM candidates ORDER BY id DESC")
    rows = cur.fetchall()
    columns = [col[0] for col in cur.description]
    cur.close()
    conn.close()

    results = []
    for r in rows:
        row_dict = dict(zip(columns, r))
        # Parse JSON fields
        try:
            row_dict["desired_positions"] = json.loads(row_dict["desired_positions"] or "[]")
        except Exception:
            row_dict["desired_positions"] = []
        try:
            row_dict["tech_stack"] = json.loads(row_dict["tech_stack"] or "[]")
        except Exception:
            row_dict["tech_stack"] = []
        results.append(row_dict)
    return results

