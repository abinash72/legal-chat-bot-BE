import os
import psycopg2
from dotenv import load_dotenv


def init_database():
    """Initialize the database and create necessary tables."""
    try:
        # Load environment variables
        load_dotenv()

        # Connect to PostgreSQL server
        conn = psycopg2.connect(
            host=os.getenv("DB_HOST"),
            database="postgres",  # Connect to default database
            user=os.getenv("DB_USER"),
            password=os.getenv("DB_PASSWORD"),
            port=os.getenv("DB_PORT"),
        )
        conn.autocommit = True
        cur = conn.cursor()

        # Create database if it doesn't exist
        cur.execute(
            "SELECT 1 FROM pg_database WHERE datname = %s", (os.getenv("DB_NAME"),)
        )
        if not cur.fetchone():
            cur.execute(f"CREATE DATABASE {os.getenv('DB_NAME')}")
            print(f"Database {os.getenv('DB_NAME')} created successfully!")

        cur.close()
        conn.close()

        # Connect to the new database
        conn = psycopg2.connect(
            host=os.getenv("DB_HOST"),
            database=os.getenv("DB_NAME"),
            user=os.getenv("DB_USER"),
            password=os.getenv("DB_PASSWORD"),
            port=os.getenv("DB_PORT"),
        )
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
        print("Tables created successfully!")

    except Exception as e:
        print(f"Error initializing database: {str(e)}")
        if "conn" in locals():
            conn.rollback()
    finally:
        if "cur" in locals():
            cur.close()
        if "conn" in locals():
            conn.close()


if __name__ == "__main__":
    print("Initializing database...")
    init_database()
    print("Database initialization complete!")
