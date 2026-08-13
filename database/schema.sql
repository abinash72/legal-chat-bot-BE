-- Drop existing tables if they exist
DROP TABLE IF EXISTS chat_history;
DROP TABLE IF EXISTS cases;
DROP TABLE IF EXISTS laws;
DROP TABLE IF EXISTS users;

-- Create users table
CREATE TABLE users (
    id SERIAL PRIMARY KEY,
    name VARCHAR(100) NOT NULL,
    email VARCHAR(100) UNIQUE NOT NULL,
    password VARCHAR(255) NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Create laws table
CREATE TABLE laws (
    id SERIAL PRIMARY KEY,
    act_name VARCHAR(255) NOT NULL,
    section_number VARCHAR(50) NOT NULL,
    section_title VARCHAR(255) NOT NULL,
    section_content TEXT NOT NULL,
    category VARCHAR(100),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Create cases table
CREATE TABLE cases (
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
);

-- Create chat_history table
CREATE TABLE chat_history (
    id SERIAL PRIMARY KEY,
    user_id INTEGER REFERENCES users(id),
    user_query TEXT NOT NULL,
    bot_response TEXT NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Create indexes for better performance
CREATE INDEX idx_users_email ON users(email);
CREATE INDEX idx_laws_category ON laws(category);
CREATE INDEX idx_cases_keywords ON cases USING GIN(keywords);
CREATE INDEX idx_chat_history_user_id ON chat_history(user_id);

-- Create indexes for better query performance
CREATE INDEX IF NOT EXISTS idx_laws_act_name ON laws(act_name);
CREATE INDEX IF NOT EXISTS idx_cases_case_number ON cases(case_number);
CREATE INDEX IF NOT EXISTS idx_cases_court_type ON cases(court_type);
CREATE INDEX IF NOT EXISTS idx_cases_judgement_date ON cases(judgement_date);

-- Create trigger to update updated_at timestamp
CREATE OR REPLACE FUNCTION update_updated_at_column()
RETURNS TRIGGER AS $$
BEGIN
    NEW.updated_at = CURRENT_TIMESTAMP;
    RETURN NEW;
END;
$$ language 'plpgsql';

CREATE TRIGGER update_laws_updated_at
    BEFORE UPDATE ON laws
    FOR EACH ROW
    EXECUTE FUNCTION update_updated_at_column();

CREATE TRIGGER update_cases_updated_at
    BEFORE UPDATE ON cases
    FOR EACH ROW
    EXECUTE FUNCTION update_updated_at_column();
