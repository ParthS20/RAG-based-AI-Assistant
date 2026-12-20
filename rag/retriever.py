#"backend/rag/retriever.py": r'''
from langchain_chroma import Chroma
from backend.config import RETRIEVER_K #Imports the configured number of chunks to retrieve. Your default is 4.

def get_retriever(vectorstore: Chroma):
    return vectorstore.as_retriever(
        search_type="similarity", #selects similarity-based retrieval
        search_kwargs={"k": RETRIEVER_K}, #requests up to four matching documents with the default configuration.
    )