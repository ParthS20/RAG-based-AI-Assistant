from pathlib import Path
from langchain_community.document_loaders import PyPDFLoader
from langchain_core.documents import Document
from langchain_text_splitters import RecursiveCharacterTextSplitter


def load_and_split_pdfs(
    documents_dir: Path,
    chunk_size: int,
    chunk_overlap: int
) -> list[Document]:

    """Load PDFs already present in the configured directory and split into chunks."""

    pdf_paths = sorted(documents_dir.glob("*.pdf"))

    if not pdf_paths:
        raise FileNotFoundError(
            f"No PDF files found in {documents_dir}. "
            "Add one or more PDFs and restart the API."
        )

    loaded: list[Document] = []

    for pdf_path in pdf_paths:
        pages = PyPDFLoader(str(pdf_path)).load()

        for page in pages:
            page.metadata["source"] = pdf_path.name

        loaded.extend(pages)

    splitter = RecursiveCharacterTextSplitter(
        chunk_size=chunk_size,
        chunk_overlap=chunk_overlap,
        add_start_index=True,
        separators=["\n\n", "\n", ". ", " ", ""],
    )

    chunks = splitter.split_documents(loaded)

    # Avoid indexing empty or whitespace-only chunks.
    return [doc for doc in chunks if doc.page_content.strip()]