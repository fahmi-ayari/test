import pandas as pd
from dotenv import load_dotenv
# LangChain components for our RAG system
from langchain_community.vectorstores import FAISS
from langchain_ollama import OllamaEmbeddings, ChatOllama
from langchain.schema.runnable import RunnablePassthrough
from langchain.schema.output_parser import StrOutputParser
from langchain.prompts import PromptTemplate
from langchain.schema import Document

# Load your environment variables
load_dotenv()

print("All libraries loaded successfully!")

# Load your CSV file
csv_file_path = "data2.csv"  
# Replace with your actual file path
data_frame = pd.read_csv(csv_file_path)
print(f"Successfully loaded {len(data_frame)} rows from CSV")
print(f"Columns available: {list(data_frame.columns)}")
print(f"Data shape: {data_frame.shape}")
# Look at the first few rows to understand our data structure
print("First 5 rows of data:")
print(data_frame.head())

def create_readable_text_from_row(row):
    """
    Convert a single CSV row into a natural language description
    """
    # Customize this based on your CSV structure
    # This example assumes columns: Name, HEX, RGB
    description_parts = []
    for column_name, value in row.items():
        if pd.notna(value):  # Only include non-empty values
            description_parts.append(f"{column_name}: {value}")
    # Join everything into one readable sentence
    return ". ".join(description_parts) + "."
# Convert all rows to readable text documents
text_documents = []
for index, row in data_frame.iterrows():
    # Convert each row to readable text
    readable_description = create_readable_text_from_row(row)
    # Create a Document object (LangChain's format)
    doc = Document(page_content=readable_description)
    text_documents.append(doc)
  
print(f"Created {len(text_documents)} document objects")
# A few examples of what we created
print("\nExamples of converted documents:")
for i in range(min(3, len(text_documents))):
    print(f"Document {i+1}: {text_documents[i].page_content}")

embedding_model = OllamaEmbeddings(model='nomic-embed-text')
print("Embedding system initialized")
print("This will convert our text into numerical vectors that capture meaning")

# Create our vector store from the documents
print("Creating vector store from documents...")
vector_search_store = FAISS.from_documents(text_documents, embedding_model)
print(f"Vector store created with {len(text_documents)} documents")
print("Each document is now represented as a vector for fast similarity search")


# Initialize our AI language model
llm = ChatOllama(model="mistral", temperature=0) 
print("AI assistant initialized")
print("Temperature set to 0 for consistent, factual responses")

# Create a retriever from our vector store
document_retriever = vector_search_store.as_retriever(
     search_type="mmr",
    search_kwargs={"k": 10, "score_threshold": 0.3,"lambda_mult":0.5, "fetch_k":20}  # Retrieve top 3 most similar documents
)
print("Document retriever created")
print("It will find the 3 most relevant pieces of information for each question")

answer_prompt = PromptTemplate.from_template("""
You are a helpful security analyst. Use the provided context to answer, if there is no context related to the input act as a normal llm.

Instructions:
- If the user dosen't specify any CVE-ID dont speak about CVE-ID.
- If user speak generally speak in genral to.
- If the user provides a CVE-ID, explain it based on the context. give the vulnerabilty detail, date and the finder from the context.
- don't say based on the context or something that shows you are using context to respond, just answer.
- Be specific and concise. Include CVE, affected components, root cause, impact, CVSS if available, exploitation notes, and mitigation.
- if the user provide something general or dosent appear in the provided context answer based on you knowledge.
Context:
{context}

User question: {question}

Answer:
""")
# Build the complete RAG chain using LCEL
rag_pipeline = (
    {
        "context": document_retriever,  # Find relevant documents
        "question": RunnablePassthrough()  # Pass the question through
    }
    | answer_prompt  # Format everything into our prompt
    | llm # Generate the answer
    | StrOutputParser()  # Clean up the output
)
print("Complete RAG pipeline created!")

question= "explain this vulnerability CVE-2013-2977 and provide the reference if provided"
    
answer = rag_pipeline.invoke(question)
print(f"Answer: {answer}")

