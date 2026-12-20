from langchain_huggingface import HuggingFaceEmbeddings
from backend.config import EMBEDDING_MODEL


def get_embeddings() -> HuggingFaceEmbeddings:
    # First run downloads the model; subsequent runs use the local Hugging Face cache.
    return HuggingFaceEmbeddings(
        model_name=EMBEDDING_MODEL,
        model_kwargs={"device": "cpu"},
        encode_kwargs={"normalize_embeddings": True},
    )