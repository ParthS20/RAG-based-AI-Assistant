Hello everyone...

This is an AI assistant project which combines the RAG functionality into it.

Structure of the application:
1) backend -> FastAPI
2) frontend -> Streamlit
3) LLM -> gemma4:12b (using Ollama)
4) embeddings model -> HuggingFace
5) 3 company files (using which the model will fetch the data and answer user queries)



1. Project structure

```text
local_rag_ai_assistant/
├── backend/
│   ├── main.py                 # FastAPI endpoints and startup lifecycle
│   ├── config.py               # Paths and environment configuration
│   ├── rag/
│   │   ├── loader.py           # PyPDFLoader + RecursiveCharacterTextSplitter
│   │   ├── embeddings.py       # Hugging Face embedding model
│   │   ├── vectorstore.py      # Persistent Chroma setup / change detection
│   │   ├── retriever.py        # Similarity retrieval
│   │   └── chain.py            # Ollama model and prompts
│   └── services/
│       └── chat_service.py     # Query rewriting, retrieval, and answer generation
├── data/
│   └── documents/              # Put existing PDFs here; no UI uploads
├── chroma_db/                  # Created automatically; persistent vector database
├── frontend/
│   └── streamlit_app.py        # Chat UI; communicates only with FastAPI
├── requirements.txt
├── .env.example
└── README.md
```



## 2. Prerequisites

- Python 3.10 or 3.11 recommended.
- Ollama installed locally.
- Enough disk space and RAM for the chosen local LLM. `llama3.1` can be several GB.
- Existing, text-readable PDF files. Scanned PDFs may need OCR before use.



