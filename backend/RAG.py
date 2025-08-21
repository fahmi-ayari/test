import os
import re
import pandas as pd
import hashlib
from datetime import datetime
from dotenv import load_dotenv

# LangChain components
from langchain_community.vectorstores import FAISS
from langchain_ollama import OllamaEmbeddings, ChatOllama
from langchain.schema.runnable import RunnablePassthrough
from langchain.schema.output_parser import StrOutputParser
from langchain.prompts import PromptTemplate
from langchain.schema import Document

# Hybrid retrieval
from langchain_community.retrievers import BM25Retriever
from langchain.retrievers.ensemble import EnsembleRetriever

load_dotenv()
print("All libraries loaded successfully!")

# Constants
VECTOR_STORE_PATH = "faiss_vector_store"
CSV_FILE_PATH = "data2.csv"
DATA_HASH_FILE = os.path.join(VECTOR_STORE_PATH, "data_hash.txt")
LAST_UPDATE_FILE = os.path.join(VECTOR_STORE_PATH, "last_update.txt")

def get_file_hash(file_path):
    """Calculate MD5 hash of a file to detect changes"""
    hash_md5 = hashlib.md5()
    with open(file_path, "rb") as f:
        for chunk in iter(lambda: f.read(4096), b""):
            hash_md5.update(chunk)
    return hash_md5.hexdigest()

def check_dataset_updated():
    """Check if the dataset has been updated since last run"""
    if not os.path.exists(VECTOR_STORE_PATH):
        return True  # Needs initial creation
    
    if not os.path.exists(DATA_HASH_FILE):
        return True  # No hash file exists
    
    current_hash = get_file_hash(CSV_FILE_PATH)
    
    with open(DATA_HASH_FILE, "r") as f:
        stored_hash = f.read().strip()
    
    return current_hash != stored_hash

def save_data_hash():
    """Save the current dataset hash for future comparison"""
    os.makedirs(VECTOR_STORE_PATH, exist_ok=True)
    current_hash = get_file_hash(CSV_FILE_PATH)
    with open(DATA_HASH_FILE, "w") as f:
        f.write(current_hash)
    
    # Also save timestamp of last update
    with open(LAST_UPDATE_FILE, "w") as f:
        f.write(datetime.now().isoformat())

def load_or_create_vector_store():
    """Load existing or create new vector store based on dataset status"""
    embedding_model = OllamaEmbeddings(model="nomic-embed-text")
    
    if not check_dataset_updated() and os.path.exists(VECTOR_STORE_PATH):
        print("Loading existing vector store (dataset unchanged)")
        return FAISS.load_local(VECTOR_STORE_PATH, embedding_model, allow_dangerous_deserialization=True)
    
    print("Dataset changed or vector store doesn't exist. Creating/updating...")
    
    # --- Load CSV ---
    try:
        df = pd.read_csv(CSV_FILE_PATH, encoding='utf-8', on_bad_lines='skip', engine='python')
        print("Successfully loaded with utf-8 encoding.")
    except UnicodeDecodeError:
        print("UTF-8 decoding failed, trying latin-1.")
        df = pd.read_csv(CSV_FILE_PATH, encoding='latin-1', on_bad_lines='skip', engine='python')
        print("Successfully loaded with latin-1 encoding.")

    # --- Find likely CVE column(s) ---
    def find_cve_column(columns):
        candidates = [c for c in columns if re.search(r"\bcve\b", c, re.I)]
        preferred = [c for c in candidates if re.search(r"^cve[-_ ]?id?$", c, re.I)]
        return preferred[0] if preferred else (candidates[0] if candidates else None)

    CVE_COL = find_cve_column(df.columns)
    if CVE_COL is None:
        print("WARNING: No column looks like a CVE column. Matching will only be semantic/keyword.")

    # --- Utility: row -> readable text ---
    def row_to_text(row):
        parts = []
        for col, val in row.items():
            if pd.notna(val):
                parts.append(f"{col}: {val}")
        return ". ".join(parts) + "."

    # --- Build Documents ---
    docs = []
    for _, row in df.iterrows():
        cve_val = str(row[CVE_COL]).strip() if CVE_COL and pd.notna(row[CVE_COL]) else ""
        readable = row_to_text(row)
        page = f"{cve_val}. {readable}" if cve_val else readable
        docs.append(Document(page_content=page, metadata={"cve": cve_val}))

    print(f"Created {len(docs)} documents")
    
    # Create and save vector store
    vector_store = FAISS.from_documents(docs, embedding_model)
    vector_store.save_local(VECTOR_STORE_PATH)
    save_data_hash()
    print("Vector store created/updated and saved")
    return vector_store

# Initialize components
vector_store = load_or_create_vector_store()
embedding_model = OllamaEmbeddings(model="nomic-embed-text")

# --- Initialize Retrievers ---
docs = [Document(page_content=doc.page_content, metadata=doc.metadata) for doc in vector_store.docstore._dict.values()]
bm25 = BM25Retriever.from_documents(docs)
bm25.k = 6

faiss_retriever = vector_store.as_retriever(
    search_type="mmr",
    search_kwargs={"k": 10, "score_threshold": 0.3,"lambda_mult":0.5, "fetch_k":20}
)

retriever = EnsembleRetriever(retrievers=[bm25, faiss_retriever], weights=[0.6, 0.4])

# --- Model ---
llm = ChatOllama(model="mistral", temperature=0)

# --- Prompt ---
answer_prompt = PromptTemplate.from_template("""
You are a helpful security analyst. Use the provided context to answer, if there is no context related to the input answer act as a normal llm.

Instructions:
- If the user dosen't specify any CVE-ID dont speak about CVE-ID.
- If user speak generally speak in genral to.
- If the user provides a CVE-ID, explain it based on the context. give the vulnerabilty detail, date and the finder from the context.
- don't say based on the context or something that shows you are using context to respond, just answer
- Be specific and concise. Include CVE, affected components, root cause, impact, CVSS if available, exploitation notes, and mitigation.
- if the user provide something general or dosent appear in the provided context answer based on you knowledge.
Context:
{context}

User question: {question}

Answer:
""")

# --- Exact CVE routing before retrieval ---
CVE_REGEX = re.compile(r"\bCVE-\d{4}-\d{4,7}\b", re.I)

def exact_cve_context(question: str):
    """If a CVE appears in the question and exists in the CSV, return that row as context."""
    if not hasattr(vector_store, 'docstore'):
        return None

    match = CVE_REGEX.search(question or "")
    if not match:
        return None

    q_cve = match.group(0).upper()
    
    ctx_docs = []
    for doc in vector_store.docstore._dict.values():
        if doc.metadata.get("cve", "").upper() == q_cve:
            ctx_docs.append(doc.page_content)
    
    return "\n\n".join(ctx_docs) if ctx_docs else None

# --- RAG pipeline with router ---
def get_context(question: str) -> str:
    exact_ctx = exact_cve_context(question)
    if exact_ctx:
        return exact_ctx

    retrieved = retriever.get_relevant_documents(question)
    if not retrieved:
        return ""
    return "\n\n".join(d.page_content for d in retrieved)

def answer_question(question: str) -> str:
    context = get_context(question)
    chain = (
        {"context": lambda _: context, "question": RunnablePassthrough()}
        | answer_prompt
        | llm
        | StrOutputParser()
    )
    return chain.invoke(question)

# --- Example Usage ---
if __name__ == "__main__":
    # Display last update time if available
    if os.path.exists(LAST_UPDATE_FILE):
        with open(LAST_UPDATE_FILE, "r") as f:
            last_update = f.read().strip()
        print(f"Vector store last updated: {last_update}")
    
    while True:
        question = input("\nEnter your question (or 'quit' to exit): ")
        if question.lower() == 'quit':
            break
        
        print("\nProcessing...")
        resp = answer_question(question)
        print("\nAnswer:", resp)