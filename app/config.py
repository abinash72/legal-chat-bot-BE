import os
from dotenv import load_dotenv
import psycopg2
from psycopg2.extras import RealDictCursor

# Load environment variables
load_dotenv()


def get_db_connection():
    """Create and return a database connection."""
    try:
        # Connect to PostgreSQL
        conn = psycopg2.connect(
            host=os.getenv("DB_HOST", "localhost"),
            database=os.getenv("DB_NAME", "legal_chatbot"),
            user=os.getenv("DB_USER", "postgres"),
            password=os.getenv("DB_PASSWORD", "0789"),
            port=os.getenv("DB_PORT", "5432"),
            cursor_factory=RealDictCursor,
        )
        return conn
    except Exception as e:
        print(f"Error connecting to database: {e}")
        raise


def init_db():
    """Initialize the database with required tables."""
    try:
        # First, connect to the default postgres database to create our database if it doesn't exist
        conn = psycopg2.connect(
            host=os.getenv("DB_HOST", "localhost"),
            database="postgres",
            user=os.getenv("DB_USER", "postgres"),
            password=os.getenv("DB_PASSWORD", "anshi4444"),
            port=os.getenv("DB_PORT", "5432"),
        )
        conn.autocommit = True
        cur = conn.cursor()

        # Check if database exists
        cur.execute(
            "SELECT 1 FROM pg_database WHERE datname = %s",
            (os.getenv("DB_NAME", "legal_chatbot"),),
        )
        if not cur.fetchone():
            # Create database if it doesn't exist
            cur.execute(f"CREATE DATABASE {os.getenv('DB_NAME', 'legal_chatbot')}")
            print(
                f"Database {os.getenv('DB_NAME', 'legal_chatbot')} created successfully!"
            )

        cur.close()
        conn.close()

        # Now connect to our database and create tables
        conn = get_db_connection()
        cur = conn.cursor()

        # Create users table
        cur.execute("""
            CREATE TABLE IF NOT EXISTS users (
                id SERIAL PRIMARY KEY,
                name VARCHAR(100) NOT NULL,
                email VARCHAR(100) UNIQUE NOT NULL,
                password VARCHAR(255) NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)

        # Create laws table
        cur.execute("""
            CREATE TABLE IF NOT EXISTS laws (
                id SERIAL PRIMARY KEY,
                act_name VARCHAR(255) NOT NULL,
                section_number VARCHAR(50) NOT NULL,
                section_title VARCHAR(255) NOT NULL,
                section_content TEXT NOT NULL,
                category VARCHAR(100),
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)

        # Create cases table
        cur.execute("""
            CREATE TABLE IF NOT EXISTS cases (
                id SERIAL PRIMARY KEY,
                case_number VARCHAR(100) NOT NULL,
                court_type VARCHAR(100) NOT NULL,
                court_name VARCHAR(255) NOT NULL,
                petitioner VARCHAR(255),
                respondent VARCHAR(255),
                judgement_date DATE,
                judgement_summary TEXT,
                full_judgement TEXT,
                keywords TEXT[],
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)

        # Create chat_history table
        cur.execute("""
            CREATE TABLE IF NOT EXISTS chat_history (
                id SERIAL PRIMARY KEY,
                user_id INTEGER REFERENCES users(id),
                user_query TEXT NOT NULL,
                bot_response TEXT NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)

        conn.commit()
        print("Database initialized successfully!")

    except Exception as e:
        print(f"Error initializing database: {e}")
        if "conn" in locals():
            conn.rollback()
        raise
    finally:
        if "cur" in locals():
            cur.close()
        if "conn" in locals():
            conn.close()
