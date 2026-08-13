import os
import psycopg2
from dotenv import load_dotenv
from database.populate_db import insert_laws, fetch_legal_data, insert_cases


def execute_schema():
    """Execute the SQL schema file to create tables and indexes."""
    try:
        # Load environment variables
        load_dotenv()

        # Connect to the database
        conn = psycopg2.connect(
            host=os.getenv("DB_HOST"),
            database=os.getenv("DB_NAME"),
            user=os.getenv("DB_USER"),
            password=os.getenv("DB_PASSWORD"),
            port=os.getenv("DB_PORT"),
        )

        # Create a cursor
        cur = conn.cursor()

        # Read and execute the schema file
        with open("schema.sql", "r") as f:
            schema_sql = f.read()
            cur.execute(schema_sql)

        # Commit the transaction
        conn.commit()
        print("Database schema created successfully!")

        # Close the cursor and connection
        cur.close()
        conn.close()

    except Exception as e:
        print(f"Error executing schema: {e}")
        if "conn" in locals():
            conn.rollback()
            conn.close()


def main():
    """Main function to set up the database."""
    try:
        # Execute the schema
        execute_schema()

        # Insert initial laws
        insert_laws()

        # Fetch and insert cases
        cases = fetch_legal_data()
        if cases:
            insert_cases(cases)

        print("Database setup completed successfully!")

    except Exception as e:
        print(f"Error during database setup: {e}")


if __name__ == "__main__":
    main()
