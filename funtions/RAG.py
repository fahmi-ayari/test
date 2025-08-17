import os
import re
import pandas as pd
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

# --- Load CSV ---
csv_file_path = "sample.csv"
df = pd.read_csv(csv_file_path)
print(f"Successfully loaded {len(df)} rows from CSV")
print(f"Columns available: {list(df.columns)}")

# --- Find likely CVE column(s) ---
def find_cve_column(columns):
    candidates = [c for c in columns if re.search(r"\bcve\b", c, re.I)]
    # prefer exact-ish names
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

# --- Build Documents (make CVE the FIRST token to help keyword retrieval) ---
docs = []
for _, row in df.iterrows():
    cve_val = str(row[CVE_COL]).strip() if CVE_COL and pd.notna(row[CVE_COL]) else ""
    readable = row_to_text(row)
    # Put CVE first to boost lexical match; also store metadata
    page = f"{cve_val}. {readable}" if cve_val else readable
    docs.append(Document(page_content=page, metadata={"cve": cve_val}))

print(f"Created {len(docs)} documents")

# --- Embeddings + Vector store ---
embedding_model = OllamaEmbeddings(model="nomic-embed-text")
print("Embedding system initialized")

vector_store = FAISS.from_documents(docs, embedding_model)
print("Vector store created")

# --- Keyword retriever (BM25) + FAISS retriever, then ensemble ---
bm25 = BM25Retriever.from_documents(docs)
bm25.k = 6  # grab more, BM25 is cheap

faiss_retriever = vector_store.as_retriever(
    search_type="similarity_score_threshold",
    search_kwargs={"k": 8, "score_threshold": 0.25}
)

retriever = EnsembleRetriever(retrievers=[bm25, faiss_retriever], weights=[0.6, 0.4])

# --- Model ---
llm = ChatOllama(model="mistral", temperature=0)

# --- Prompt ---
answer_prompt = PromptTemplate.from_template("""
You are a helpful security analyst. Use ONLY the provided context to answer.

Instructions:
- If the user provides a CVE-ID, explain it based on the context. If multiple candidates appear, pick the best matching one and say why.
-don't say based on the context or something that shows you are using context to respond, just answer
- If the answer is not in the context, say exactly: "I don't have that information in the data."
- Be specific and concise. Include CVE, affected components, root cause, impact, CVSS if available, exploitation notes, and mitigation.

Context:
{context}

User question: {question}

Answer:
""")

# --- Exact CVE routing before retrieval ---
CVE_REGEX = re.compile(r"\bCVE-\d{4}-\d{4,7}\b", re.I)

def exact_cve_context(question: str):
    """If a CVE appears in the question and exists in the CSV, return that row as context."""
    if CVE_COL is None:
        return None  # no direct match possible

    match = CVE_REGEX.search(question or "")
    if not match:
        return None

    q_cve = match.group(0).upper()
    # normalize CVE column entries
    df_norm = df.copy()
    df_norm[CVE_COL] = df_norm[CVE_COL].astype(str).str.upper().str.strip()

    rows = df_norm[df_norm[CVE_COL] == q_cve]
    if rows.empty:
        return None

    # If multiple rows (variants), include them all
    ctx_docs = []
    for _, r in rows.iterrows():
        ctx_docs.append(row_to_text(r))
    return "\n\n".join(ctx_docs)

# --- RAG pipeline with router ---
def get_context(question: str) -> str:
    # 1) Exact match if a CVE is in the question and present in CSV
    exact_ctx = exact_cve_context(question)
    if exact_ctx:
        return exact_ctx

    # 2) Hybrid retrieval (BM25 + FAISS)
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

# --- Example ---
question = "what is the CVE id of this vulnerability descritption : TCP RST denial of service in FreeBSD "
print("Q:", question)
resp = answer_question(question)
print("Answer:", resp)
