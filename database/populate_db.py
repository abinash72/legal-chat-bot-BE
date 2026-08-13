import os
import requests
from app.config import get_db_connection
from dotenv import load_dotenv
import json
from typing import List, Dict
import psycopg2
from datetime import datetime

load_dotenv()

LEGAL_API_BASE = "https://api.indiankanoon.org"
LEGAL_API_KEY = os.getenv("LEGAL_API_KEY")


def get_db_connection():
    """Create and return a database connection."""
    return psycopg2.connect(
        host=os.getenv("DB_HOST"),
        database=os.getenv("DB_NAME"),
        user=os.getenv("DB_USER"),
        password=os.getenv("DB_PASSWORD"),
        port=os.getenv("DB_PORT"),
    )


def fetch_legal_data():
    """Fetch legal data from Indian Kanoon API"""
    try:
        # Fetch recent Supreme Court cases
        sc_response = requests.get(
            f"{LEGAL_API_BASE}/search",
            params={"court": "supreme", "limit": 100, "api_key": LEGAL_API_KEY},
        )
        sc_cases = sc_response.json() if sc_response.status_code == 200 else []

        # Fetch recent High Court cases
        hc_response = requests.get(
            f"{LEGAL_API_BASE}/search",
            params={"court": "high", "limit": 100, "api_key": LEGAL_API_KEY},
        )
        hc_cases = hc_response.json() if hc_response.status_code == 200 else []

        return {"supreme_court": sc_cases, "high_court": hc_cases}
    except Exception as e:
        print(f"Error fetching legal data: {str(e)}")
        return None


def insert_laws():
    """Insert initial laws into the database."""
    try:
        conn = get_db_connection()
        cur = conn.cursor()

        # Sample laws data
        laws = [
            {
                "act_name": "Indian Penal Code",
                "section_number": "302",
                "section_title": "Punishment for murder",
                "section_content": "Whoever commits murder shall be punished with death, or imprisonment for life, and shall also be liable to fine.",
                "category": "Criminal Law",
            },
            {
                "act_name": "Indian Contract Act",
                "section_number": "10",
                "section_title": "What agreements are contracts",
                "section_content": "All agreements are contracts if they are made by the free consent of parties competent to contract, for a lawful consideration and with a lawful object, and are not hereby expressly declared to be void.",
                "category": "Contract Law",
            },
        ]

        # Insert laws
        for law in laws:
            cur.execute(
                "INSERT INTO laws (act_name, section_number, section_title, section_content, category, created_at, updated_at) VALUES (%s, %s, %s, %s, %s, %s, %s)",
                (
                    law["act_name"],
                    law["section_number"],
                    law["section_title"],
                    law["section_content"],
                    law["category"],
                    datetime.now(),
                    datetime.now(),
                ),
            )

        conn.commit()
        print("Initial laws inserted successfully!")

    except Exception as e:
        print(f"Error inserting laws: {e}")
        if "conn" in locals():
            conn.rollback()
    finally:
        if "cur" in locals():
            cur.close()
        if "conn" in locals():
            conn.close()


def insert_cases(conn, cur, cases_data: Dict):
    """Insert cases into the database"""
    for case in cases_data.get("supreme_court", []):
        cur.execute(
            """
            INSERT INTO cases (
                case_number, court_type, court_name, petitioner, respondent,
                judgement_date, judgement_summary, full_judgement, keywords, created_at, updated_at
            )
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
        """,
            (
                case.get("case_number"),
                "Supreme Court",
                "Supreme Court of India",
                case.get("petitioner"),
                case.get("respondent"),
                case.get("judgement_date"),
                case.get("summary"),
                case.get("full_text"),
                case.get("keywords", []),
                datetime.now(),
                datetime.now(),
            ),
        )

    for case in cases_data.get("high_court", []):
        cur.execute(
            """
            INSERT INTO cases (
                case_number, court_type, court_name, petitioner, respondent,
                judgement_date, judgement_summary, full_judgement, keywords, created_at, updated_at
            )
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
        """,
            (
                case.get("case_number"),
                "High Court",
                case.get("court_name"),
                case.get("petitioner"),
                case.get("respondent"),
                case.get("judgement_date"),
                case.get("summary"),
                case.get("full_text"),
                case.get("keywords", []),
                datetime.now(),
                datetime.now(),
            ),
        )


def main():
    conn = get_db_connection()
    cur = conn.cursor()

    try:
        # Fetch legal data
        legal_data = fetch_legal_data()
        if legal_data:
            # Insert laws
            insert_laws()

            # Insert cases
            insert_cases(conn, cur, legal_data)

            conn.commit()
            print("Database populated successfully!")
        else:
            print("Failed to fetch legal data")
    except Exception as e:
        print(f"Error populating database: {str(e)}")
        conn.rollback()
    finally:
        cur.close()
        conn.close()


if __name__ == "__main__":
    main()
