# Legal Chatbot Backend

This backend powers the legal chatbot application, including:

- user authentication and DB access
- legal Q&A using a LangChain + Together API flow
- document analysis using uploaded PDFs/DOCX/TXT files
- legal model and summarization features

## Prerequisites

Before starting the backend, make sure you have the following installed:

- Python 3.10+
- PostgreSQL
- Git
- Virtual environment support
- Access to required API keys for Together/OpenAI/Indian Kanoon

## Project Structure

```text
legal-chat-bot-BE/
├── app/
│   ├── __init__.py
│   └── config.py
├── database/
│   ├── __init__.py
│   ├── init_db.py
│   ├── populate_db.py
│   ├── setup_db.py
│   ├── schema.sql
│   ├── database.sql
│   └── ...
├── services/
│   ├── __init__.py
│   ├── legal_qs_ans.py
│   ├── legal_bert.py
│   └── document_analysis.py
├── .env
├── .gitignore
├── requirements.txt
├── setup.py
└── README.md
```

## 1. Create a virtual environment

On Windows:

```powershell
cd legal-chat-bot-BE
python -m venv venv
.\venv\Scripts\Activate.ps1
```

On macOS/Linux:

```bash
cd legal-chat-bot-BE
python3 -m venv venv
source venv/bin/activate
```

## 2. Install dependencies

```bash
pip install --upgrade pip
pip install -r requirements.txt
```

If you are missing any package, install it separately as needed, for example:

```bash
pip install flask flask-cors python-dotenv psycopg2-binary PyJWT bcrypt requests
```

## 3. Configure environment variables

The backend expects a local `.env` file in the root folder. The easiest way is to copy the template from [.env.example](.env.example) and replace the sample values with your own local settings.

Required variables for normal local startup:

```env
DB_HOST=localhost
DB_NAME=legal_chatbot
DB_USER=postgres
DB_PASSWORD=your_postgres_password
DB_PORT=5432

JWT_SECRET=change_this_to_a_long_random_secret
TOGETHER_API_KEY=your_together_api_key
LEGAL_API_KEY=your_indian_kanoon_api_key

FLASK_APP=services.legal_qs_ans
FLASK_ENV=development
FLASK_HOST=0.0.0.0
FLASK_PORT=5000
DEBUG=True
```

Optional or legacy values that may appear in older setup notes:

```env
MODEL_NAME=bert-base-uncased
MODEL_CACHE_DIR=./model_cache
MAX_SEQUENCE_LENGTH=512
BATCH_SIZE=8
TEMPERATURE=0.7
TOP_P=0.9
OPENAI_API_KEY=your_openai_key_if_needed
SMTP_SERVER=smtp.gmail.com
SMTP_PORT=587
SMTP_USERNAME=your_email@example.com
SMTP_PASSWORD=your_email_app_password
```

Important:

- never commit `.env` to Git
- use a local PostgreSQL user and password that works on your machine
- keep all API keys private
- keep the DB name consistent with your PostgreSQL database

## 4. Set up PostgreSQL locally

1. Install PostgreSQL and make sure the PostgreSQL service is running.
2. Create a database user if needed.
3. Create the database used by the app:

```bash
createdb -U postgres legal_chatbot
```

If you are using the PostgreSQL shell instead:

```sql
CREATE DATABASE legal_chatbot;
```

4. Confirm your `.env` values match your local PostgreSQL configuration.
5. Initialize the tables:

```bash
python database/init_db.py
```

You can also run the schema setup script:

```bash
python database/setup_db.py
```

## 5. Start the backend server

The main legal Q&A API entrypoint is:

```bash
python -m services.legal_qs_ans
```

This starts the Flask server on:

```text
http://localhost:5000
```

## 6. Other backend services

### Document analysis service

```bash
python -m services.document_analysis
```

This runs on port `5001`.

### Legal BERT service

```bash
python -m services.legal_bert
```

## 7. Useful development commands

Check Python syntax:

```bash
python -m compileall app database services
```

Run a single module directly:

```bash
python -m services.legal_qs_ans
```

Check Git status:

```bash
git status
```

## 8. Common issues

### PostgreSQL connection error

- verify PostgreSQL is running
- confirm the values in `.env` match your local setup
- check that the database `legal_chatbot` exists
- confirm the user has database creation and access permissions

### Missing environment variables

- ensure `.env` exists in the backend root
- confirm all required values are set before starting the app
- if a service fails at startup, check the terminal output for a missing key or invalid DB connection

### Module import errors

- activate the virtual environment
- reinstall dependencies with `pip install -r requirements.txt`
- run commands from the backend folder root

## 9. Local developer workflow

A typical local setup would look like this:

1. Activate the virtual environment
2. Install dependencies
3. Copy [.env.example](.env.example) to `.env`
4. Fill in actual local DB and API credentials
5. Start PostgreSQL
6. Run `python database/init_db.py`
7. Start the backend with `python -m services.legal_qs_ans`

## 10. Notes

This project is organized into app, database, and services modules so developers can work on the backend without keeping everything in a single root-level script. Keep configuration values in `.env`, keep data access in `database/`, and keep API logic in `services/`.

## 11. Support

If a developer is onboarding to this project, share the `.env.example` file and this README together so they can set up the backend correctly on their local machine.
