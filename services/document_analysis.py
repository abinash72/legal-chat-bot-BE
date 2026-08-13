import os
import tempfile
import traceback
from flask import Flask, request, jsonify
from flask_cors import CORS
from dotenv import load_dotenv
from langchain_community.llms import Together
from langchain_community.vectorstores import Chroma
from langchain_community.embeddings import HuggingFaceEmbeddings
from langchain_community.document_loaders import (
    PyPDFLoader,
    Docx2txtLoader,
    TextLoader,
)
from langchain.text_splitter import CharacterTextSplitter
from langchain.chains import RetrievalQA
from langchain.prompts import PromptTemplate

# Load environment variables
load_dotenv()

# Configuration
TOGETHER_API_KEY = os.getenv("TOGETHER_API_KEY")
UPLOAD_FOLDER = "uploads"
ALLOWED_EXTENSIONS = {"pdf", "docx", "txt"}

if not os.path.exists(UPLOAD_FOLDER):
    os.makedirs(UPLOAD_FOLDER)

if not TOGETHER_API_KEY:
    print("Warning: TOGETHER_API_KEY environment variable not set.")


# --- Prompt Template ---
def get_prompt_template(role):
    role_description = (
        "Plaintiff (the party initiating the case)"
        if role == "Plaintiff"
        else "Defendant (the party responding to the case)"
    )

    return f"""
You are a helpful legal assistant analyzing a provided document based on Indian law from the perspective of the **{role_description}**.

Use only the context provided from the document and general knowledge of Indian laws (IPC, CrPC, Constitution etc.) if relevant to the question.
Focus your analysis on points relevant to the **{role}**.
Include article/section references FROM THE DOCUMENT if they are present and relevant to the answer. Be concise.

Context:
{{context}}

Question:
{{question}}

Provide a clear answer based primarily on the document context, tailored for the **{role}**. If the document doesn't contain the answer, state that.
Answer:"""


# --- Flask App Setup ---
app = Flask(__name__)
CORS(app)


# --- Helper Functions ---
def allowed_file(filename):
    return "." in filename and filename.rsplit(".", 1)[1].lower() in ALLOWED_EXTENSIONS


def get_document_loader(file_path, file_extension):
    """Get the appropriate document loader based on file extension."""
    if file_extension == "pdf":
        return PyPDFLoader(file_path)
    elif file_extension == "docx":
        return Docx2txtLoader(file_path)
    elif file_extension == "txt":
        return TextLoader(file_path)
    else:
        raise ValueError(f"Unsupported file type: {file_extension}")


# --- API Routes ---
@app.route("/api/document/analyze", methods=["POST"])
def analyze_document():
    if "file" not in request.files:
        return jsonify({"error": "No file part"}), 400

    file = request.files["file"]
    question = request.form.get("question")
    role = request.form.get("role", "Plaintiff")

    if not question:
        return jsonify({"error": "No question provided"}), 400

    if file.filename == "":
        return jsonify({"error": "No selected file"}), 400

    if file and allowed_file(file.filename):
        try:
            file_extension = file.filename.rsplit(".", 1)[1].lower()

            with tempfile.NamedTemporaryFile(
                delete=False, suffix=f".{file_extension}", dir=UPLOAD_FOLDER
            ) as tmp:
                file.save(tmp.name)
                tmp_path = tmp.name

            print(f"File saved temporarily to: {tmp_path}")

            loader = get_document_loader(tmp_path, file_extension)
            pages = loader.load()
            if not pages:
                os.unlink(tmp_path)
                return (
                    jsonify({"error": "Could not load document or document is empty"}),
                    400,
                )

            text_splitter = CharacterTextSplitter(chunk_size=1000, chunk_overlap=100)
            chunks = text_splitter.split_documents(pages)
            print(f"Document split into {len(chunks)} chunks.")

            embeddings = HuggingFaceEmbeddings(
                model_name="sentence-transformers/all-MiniLM-L6-v2"
            )
            vectorstore = Chroma.from_documents(chunks, embeddings)
            print("Vector store created.")

            if not TOGETHER_API_KEY:
                os.unlink(tmp_path)
                return (
                    jsonify(
                        {"error": "Together API Key is not configured on the server."}
                    ),
                    500,
                )

            llm = Together(
                model="meta-llama/Llama-3.3-70B-Instruct-Turbo-Free",
                temperature=0.2,
                together_api_key=TOGETHER_API_KEY,
            )

            current_prompt_template = get_prompt_template(role)
            PROMPT = PromptTemplate(
                template=current_prompt_template,
                input_variables=["context", "question"],
            )
            chain_type_kwargs = {"prompt": PROMPT}

            qa_chain = RetrievalQA.from_chain_type(
                llm=llm,
                chain_type="stuff",
                retriever=vectorstore.as_retriever(),
                chain_type_kwargs=chain_type_kwargs,
                return_source_documents=False,
            )
            print("QA Chain created. Running query...")

            response = qa_chain.invoke({"query": question})
            answer = response.get("result", "No answer found.")
            print("Query completed.")

            os.unlink(tmp_path)
            print(f"Temporary file {tmp_path} deleted.")

            return jsonify({"answer": answer})

        except Exception as e:
            print(f"Error during analysis: {e}")
            traceback.print_exc()
            if "tmp_path" in locals() and os.path.exists(tmp_path):
                try:
                    os.unlink(tmp_path)
                    print(f"Temporary file {tmp_path} deleted after error.")
                except OSError as unlink_err:
                    print(
                        f"Error deleting temporary file {tmp_path} after error: {unlink_err}"
                    )

            return jsonify({"error": f"An internal error occurred: {str(e)}"}), 500
    else:
        return (
            jsonify(
                {
                    "error": "Invalid file type. Only PDF, DOCX, and TXT files are allowed."
                }
            ),
            400,
        )


# --- Run Flask App ---
if __name__ == "__main__":
    app.run(debug=True, port=5001)
