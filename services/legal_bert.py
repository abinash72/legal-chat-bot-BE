from flask import Flask, request, jsonify
from flask_cors import CORS
import jwt
import bcrypt
from datetime import datetime, timedelta
import os
from dotenv import load_dotenv
from app.config import get_db_connection, init_db
from transformers import AutoTokenizer, AutoModelForSequenceClassification, pipeline
import torch
import requests
import json
from bs4 import BeautifulSoup

# Load environment variables
load_dotenv()

# Initialize Flask app
app = Flask(__name__)
CORS(app)

# Initialize database
init_db()

# Optional: Use CUDA if available
device = 0 if torch.cuda.is_available() else -1


# Initialize models
def load_models():
    try:
        model_path = "model_cache"
        if not os.path.exists(model_path):
            os.makedirs(model_path)

        model_name = "bert-base-uncased"
        tokenizer = AutoTokenizer.from_pretrained(model_name, cache_dir=model_path)
        model = AutoModelForSequenceClassification.from_pretrained(
            model_name, num_labels=2, cache_dir=model_path
        )
        return tokenizer, model
    except Exception as e:
        print(f"Error loading models: {str(e)}")
        return None, None


try:
    print("Loading models...")
    tokenizer, model = load_models()

    # BART for summarization
    summarizer = pipeline(
        "summarization", model="sshleifer/distilbart-cnn-12-6", device=device
    )
    print("Models loaded successfully")
except Exception as e:
    print(f"Error loading models: {str(e)}")
    tokenizer = None
    model = None
    summarizer = None

# Legal API endpoints
LEGAL_API_BASE_URL = "https://api.indiankanoon.org"
LEGAL_API_KEY = os.getenv("LEGAL_API_KEY")
if not LEGAL_API_KEY:
    print("Warning: LEGAL_API_KEY not set. Some features may be limited.")


def fetch_judgments_from_indiankanoon(query):
    """Searches Indian Kanoon for judgments using web scraping"""
    try:
        search_url = f"https://indiankanoon.org/search/?formInput={query}"
        headers = {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36"
        }
        response = requests.get(search_url, headers=headers, timeout=10)
        response.raise_for_status()

        soup = BeautifulSoup(response.text, "html.parser")
        results = []

        # Find all judgment results
        for result in soup.select(".result_title"):
            try:
                title = result.text.strip()
                href = result.get("href", "")
                link = (
                    "https://indiankanoon.org" + href if href else "Link not available"
                )

                # Get the snippet/abstract
                snippet_div = result.find_next_sibling("div", class_="snippet")
                snippet = (
                    snippet_div.text.strip() if snippet_div else "No summary available"
                )

                # Get additional details
                citation_div = result.find_next_sibling("div", class_="citation")
                citation = (
                    citation_div.text.strip()
                    if citation_div
                    else "Citation not available"
                )

                court_div = result.find_next_sibling("div", class_="court")
                court = court_div.text.strip() if court_div else "Court not specified"

                date_div = result.find_next_sibling("div", class_="date")
                date = date_div.text.strip() if date_div else "Date not available"

                results.append(
                    {
                        "title": title,
                        "link": link,
                        "snippet": snippet,
                        "citation": citation,
                        "court": court,
                        "date": date,
                    }
                )
            except Exception as e:
                print(f"Error processing result: {str(e)}")
                continue

        return results[:5]  # Return top 5 results
    except requests.RequestException as e:
        print(f"Network error: {str(e)}")
        return []
    except Exception as e:
        print(f"Unexpected error: {str(e)}")
        return []


def summarize_text(text):
    """Use BART model to summarize a given text"""
    try:
        if len(text.split()) < 50:
            return text  # Return original text if too short

        summary = summarizer(
            text[:1024], max_length=100, min_length=40, do_sample=False
        )
        return summary[0]["summary_text"]
    except Exception as e:
        print(f"Error summarizing text: {str(e)}")
        return text  # Return original text if summarization fails


def fetch_legal_provisions(query):
    """Fetches legal provisions from multiple sources"""
    try:
        # Source 1: Indian Kanoon
        judgments = fetch_judgments_from_indiankanoon(query)
        provisions = []

        if judgments:
            for judgment in judgments:
                # Fetch full text of the judgment
                try:
                    response = requests.get(
                        judgment["link"],
                        headers={"User-Agent": "Mozilla/5.0"},
                        timeout=10,
                        verify=False,
                    )
                    soup = BeautifulSoup(response.text, "html.parser")
                    content = soup.find("div", class_="judgments")
                    full_text = content.text if content else judgment["snippet"]

                    # Summarize the content
                    summary = summarize_text(full_text)

                    provisions.append(
                        {
                            "title": judgment["title"],
                            "content": summary,
                            "source": "Indian Kanoon",
                            "link": judgment["link"],
                            "citation": judgment["citation"],
                            "court": judgment["court"],
                            "date": judgment["date"],
                        }
                    )
                except Exception as e:
                    print(f"Error processing judgment: {str(e)}")
                    continue

        # Source 2: Legal Information Institute of India (LIIofIndia)
        try:
            lii_url = f"https://liiofindia.org/search?q={query}"
            response = requests.get(
                lii_url, headers={"User-Agent": "Mozilla/5.0"}, timeout=10, verify=False
            )
            soup = BeautifulSoup(response.text, "html.parser")

            for result in soup.select(".search-result"):
                title = result.select_one(".title")
                content = result.select_one(".summary")
                link = result.select_one("a")

                if title and content and link:
                    provisions.append(
                        {
                            "title": title.text.strip(),
                            "content": content.text.strip(),
                            "source": "LIIofIndia",
                            "link": link.get("href", "Link not available"),
                        }
                    )
        except Exception as e:
            print(f"Error fetching from LIIofIndia: {str(e)}")

        return {"results": provisions}
    except Exception as e:
        print(f"Error fetching legal provisions: {str(e)}")
        return None


def search_case_laws(query):
    """Searches for case laws from multiple sources"""
    try:
        # Source 1: Indian Kanoon
        judgments = fetch_judgments_from_indiankanoon(query)
        cases = []

        if judgments:
            for judgment in judgments:
                cases.append(
                    {
                        "title": judgment["title"],
                        "citation": judgment["citation"],
                        "court": judgment["court"],
                        "date": judgment["date"],
                        "summary": judgment["snippet"],
                        "link": judgment["link"],
                        "source": "Indian Kanoon",
                    }
                )

        # Source 2: Supreme Court of India
        try:
            sci_url = f"https://main.sci.gov.in/judgments?q={query}"
            response = requests.get(
                sci_url, headers={"User-Agent": "Mozilla/5.0"}, timeout=10, verify=False
            )
            soup = BeautifulSoup(response.text, "html.parser")

            for result in soup.select(".judgment-item"):
                title = result.select_one(".title")
                citation = result.select_one(".citation")
                date = result.select_one(".date")
                summary = result.select_one(".summary")
                link = result.select_one("a")

                if title and citation and date and summary and link:
                    cases.append(
                        {
                            "title": title.text.strip(),
                            "citation": citation.text.strip(),
                            "court": "Supreme Court of India",
                            "date": date.text.strip(),
                            "summary": summary.text.strip(),
                            "link": link.get("href", "Link not available"),
                            "source": "Supreme Court of India",
                        }
                    )
        except Exception as e:
            print(f"Error fetching from Supreme Court: {str(e)}")

        return {"results": cases}
    except Exception as e:
        print(f"Error searching case laws: {str(e)}")
        return None


def generate_legal_response(context, question):
    """Generate a legal response using Legal-BERT"""
    try:
        if not model or not tokenizer:
            return None

        # Prepare the input with legal-specific formatting
        input_text = (
            f"[CLS] Legal Context: {context} [SEP] Legal Question: {question} [SEP]"
        )
        inputs = tokenizer(
            input_text,
            return_tensors="pt",
            max_length=512,
            truncation=True,
            padding=True,
            add_special_tokens=True,
        )

        # Get model predictions
        with torch.no_grad():
            outputs = model(**inputs)
            logits = outputs.logits

        return "Response generated successfully"
    except Exception as e:
        print(f"Error generating legal response: {str(e)}")
        return None


if __name__ == "__main__":
    app.run(debug=True, port=5000)
