import hashlib
import json
from pathlib import Path

from langchain_chroma import Chroma
from langchain_core.documents import Document

from backend.config import (
    CHROMA_DIR,
    DOCUMENTS_DIR,
    CHUNK_SIZE,
    CHUNK_OVERLAP,
)

from backend.rag.embeddings import get_embeddings
from backend.rag.loader import load_and_split_pdfs

COLLECTION_NAME = "local_pdf_assistant"
MANIFEST_NAME = ".source_manifest.json"

def _source_manifest() -> dict[str, str]:
    result = {}
    for path in sorted(DOCUMENTS_DIR.glob("*.pdf")):
        digest = hashlib.sha256(path.read_bytes()).hexdigest()
        result[path.name] = digest
    return result

def _read_saved_manifest() -> dict[str, str] | None:
    manifest_path = CHROMA_DIR / MANIFEST_NAME
    try:
        return json.loads(manifest_path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return None

def _write_manifest(manifest: dict[str, str]) -> None:
    CHROMA_DIR.mkdir(parents=True, exist_ok=True)
    (CHROMA_DIR / MANIFEST_NAME).write_text(
        json.dumps(manifest, indent=2), encoding="utf-8"
    )

def build_or_load_vectorstore() -> Chroma:
    """
    Reuse persisted vectors if the PDF file hashes are unchanged.
    Rebuild the collection when PDFs are added, removed, or modified.
    """
    CHROMA_DIR.mkdir(parents=True, exist_ok=True)
    manifest = _source_manifest()
    if not manifest:
        raise FileNotFoundError(
            f"No PDF files found in {DOCUMENTS_DIR}. Add PDFs before starting FastAPI."
        )

    embeddings = get_embeddings()
    existing_manifest = _read_saved_manifest()
    if existing_manifest == manifest:
        # Opening the persistent store does not re-embed documents.
        return Chroma(
            collection_name=COLLECTION_NAME,
            embedding_function=embeddings,
            persist_directory=str(CHROMA_DIR),
        )

    # Source set changed: replace this application's collection to avoid stale chunks.
    store = Chroma(
        collection_name=COLLECTION_NAME,
        embedding_function=embeddings,
        persist_directory=str(CHROMA_DIR),
    )
    try:
        store.delete_collection()
    except Exception:
        pass

    chunks: list[Document] = load_and_split_pdfs(
        DOCUMENTS_DIR, CHUNK_SIZE, CHUNK_OVERLAP
    )
    if not chunks:
        raise ValueError("PDFs were found, but no readable text chunks were extracted.")
    store = Chroma.from_documents(
        documents=chunks,
        embedding=embeddings,
        collection_name=COLLECTION_NAME,
        persist_directory=str(CHROMA_DIR),
    )
    _write_manifest(manifest)
    return store
