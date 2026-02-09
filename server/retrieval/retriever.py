
import os
from dotenv import load_dotenv
from langchain_openai import AzureOpenAIEmbeddings
from langchain_community.vectorstores import Chroma

load_dotenv()

CHROMA_PATH = "server/retrieval/chroma_db"

def get_retriever():
    embeddings = AzureOpenAIEmbeddings(
        azure_deployment=os.getenv("AOAI_DEPLOY_EMBED_3_SMALL"),
        openai_api_version="2023-05-15",
        azure_endpoint=os.getenv("AOAI_ENDPOINT"),
        api_key=os.getenv("AOAI_API_KEY"),
    )
    
    if not os.path.exists(CHROMA_PATH):
        # Fallback or error if DB doesn't exist
        print("Warning: ChromaDB not found. Please run ingest.py first.")
        return None

    db = Chroma(persist_directory=CHROMA_PATH, embedding_function=embeddings)
    return db.as_retriever(search_kwargs={"k": 3})

def retrieve_health_info(query: str) -> str:
    """Useful to retrieve health, fitness, and nutrition guidelines."""
    retriever = get_retriever()
    if not retriever:
        return "No health knowledge found."
    
    docs = retriever.invoke(query)
    return "\n\n".join([doc.page_content for doc in docs])
