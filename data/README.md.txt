# Local PDF documents

Place your existing `.pdf` files in this directory before starting FastAPI, for example:

- `company_policy.pdf`
- `employee_handbook.pdf`
- `product_documentation.pdf`

There is intentionally no PDF upload feature in the Streamlit UI. The backend reads PDFs from this folder at startup. If you add, remove, or change PDFs, restart FastAPI; the application compares file hashes and rebuilds the Chroma collection only when the source set changes.

Do not put confidential documents here unless you are comfortable with the local machine and users who can access the app.



# Local PDF AI Assistant

A beginner-friendly local Retrieval-Augmented Generation (RAG) app using FastAPI, LangChain, Ollama, ChromaDB, Hugging Face embeddings, and Streamlit. No OpenAI or paid APIs are used.

## 1. Project structure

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

## 3. Install Ollama and download a model

Install Ollama from <https://ollama.com/download> for your operating system.

Then start Ollama if it is not already running and pull the model:

```bash
ollama pull llama3.1
ollama list
ollama run llama3.1
```

Exit the interactive model session with `/bye`. The app expects Ollama at `http://localhost:11434` by default. You can choose a different locally installed model by setting `OLLAMA_MODEL` in `.env`.

## 4. Add your PDFs

Copy PDFs into `data/documents/`, for example:

```text
data/documents/
├── company_policy.pdf
├── employee_handbook.pdf
└── product_documentation.pdf
```

There is deliberately no PDF uploader in Streamlit. PDFs are loaded by the backend on startup. If no PDFs are present, startup fails with a clear error; add PDFs and start the backend again.

## 5. Create the Python environment

From the project root:

### macOS / Linux

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
pip install -r requirements.txt
cp .env.example .env
```

### Windows PowerShell

```powershell
py -3.11 -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
Copy-Item .env.example .env
```

The first run may download the Hugging Face embedding model and the Python dependencies. These downloads are not paid API calls; inference runs locally. For a fully offline first run, pre-cache the model and Python packages before disconnecting from the internet.

## 6. Start FastAPI

Run from the project root (the directory containing `backend/`):

```bash
uvicorn backend.main:app --host 127.0.0.1 --port 8000
```

The first startup loads the PDFs, splits them, embeds the chunks, and writes the persistent Chroma database. On later startups, if the PDFs have not changed, the existing database is reused rather than re-embedding all chunks.

Check readiness:

- <http://127.0.0.1:8000/health>
- <http://127.0.0.1:8000/docs>

Example API request:

```bash
curl -X POST http://127.0.0.1:8000/chat \
  -H "Content-Type: application/json" \
  -d '{"message":"What is this document about?","history":[]}'
```

Example request with conversation context:

```json
{
  "message": "How many days are allowed?",
  "history": [
    {"role": "user", "content": "What is the leave policy?"},
    {"role": "assistant", "content": "The policy describes annual leave and sick leave."}
  ]
}
```

The response shape is:

```json
{"answer": "The answer generated from retrieved document context."}
```

The `history` field is optional, so the simple request containing only `message` also works.

## 7. Start Streamlit

Open a second terminal, activate the same virtual environment, and run from the project root:

```bash
streamlit run frontend/streamlit_app.py
```

Open the local URL printed by Streamlit, usually <http://localhost:8501>. The UI calls the FastAPI `/chat` endpoint with `requests`. It has chat history, a spinner, error messages, and a clear-chat button. It does not upload or read PDF files in the browser.

If FastAPI runs at a different address, set `ASSISTANT_API_URL`, for example:

```bash
ASSISTANT_API_URL=http://127.0.0.1:8000 streamlit run frontend/streamlit_app.py
```

In PowerShell:

```powershell
$env:ASSISTANT_API_URL="http://127.0.0.1:8000"
streamlit run frontend/streamlit_app.py
```

## 8. How the RAG pipeline works

1. **Load:** `PyPDFLoader` extracts page text and metadata from each PDF in `data/documents/`.
2. **Chunk:** `RecursiveCharacterTextSplitter` divides long pages into overlapping chunks so retrieval can find focused passages.
3. **Embed:** `sentence-transformers/all-MiniLM-L6-v2` converts each chunk to a vector locally.
4. **Persist:** Chroma stores vectors, text, and metadata under `chroma_db/`.
5. **Reuse:** A SHA-256 manifest tracks PDF contents. If filenames and file contents are unchanged, the existing Chroma collection is reopened. If a PDF is added, removed, or modified, the collection is rebuilt at the next API startup.
6. **Resolve follow-ups:** A small Ollama prompt rewrites a follow-up such as “How many days?” into a standalone retrieval query using recent chat history.
7. **Retrieve:** Chroma similarity search returns the most relevant chunks.
8. **Answer:** The answer prompt supplies retrieved passages and conversation history to Ollama. It instructs the model not to invent facts and to use the exact fallback sentence when document evidence is missing.

## 9. Example questions

Try questions grounded in the PDFs you provide:

- “Summarize the employee handbook.”
- “What is the leave policy?”
- “How many days of annual leave are allowed?”
- “What is the process for requesting leave?”
- “What warranty does the product documentation describe?”
- “Which document mentions the expense approval process?”
- “What does the documentation say about troubleshooting?”
- Follow-up: “Does that apply to contractors too?”

The answer depends on what the PDFs actually contain. When relevant evidence is absent, the assistant is instructed to respond: `I could not find this information in the provided documents.`

## 10. Common errors and fixes

### `No PDF files found`
Add one or more `.pdf` files to `data/documents/`, then restart FastAPI. Only PDFs directly in that folder are loaded; subfolders are not scanned.

### `Connection refused` / Ollama not reachable
Start the Ollama service/application. Check `ollama list` and verify `OLLAMA_BASE_URL` in `.env`. The default is `http://localhost:11434`.

### Model not found
Run `ollama pull llama3.1` or set `OLLAMA_MODEL` to a model shown by `ollama list`. Restart FastAPI after changing `.env`.

### First startup is slow
The embedding model may need to download and the PDFs need to be embedded. Later starts reuse the database while source PDFs remain unchanged.

### PDF text is missing or garbled
Some PDFs are scanned images or have unusual text encoding. Run OCR first (for example, with an OCR tool) and save a searchable PDF, then restart FastAPI.

### Chroma or embedding dependency errors
Use a clean virtual environment and reinstall with `pip install -r requirements.txt`. If upgrading packages in an existing environment, review LangChain package compatibility and avoid mixing old and new environments.

### Streamlit says it cannot connect to FastAPI
Start the backend in a separate terminal and check `http://127.0.0.1:8000/health`. If you changed the API host or port, set `ASSISTANT_API_URL` accordingly.

### Answers are slow or the model runs out of memory
Use a smaller Ollama model, reduce `RETRIEVER_K`, or run on hardware with more memory. Set `OLLAMA_MODEL` in `.env` to the exact model name returned by `ollama list`.

### Changed PDFs but old answers persist
Stop and restart FastAPI. The app checks the source file hashes at startup and rebuilds the collection when the PDF set changes. Do not manually edit Chroma files while the app is running.

## 11. Configuration

Copy `.env.example` to `.env`. Defaults are intended for local development. Useful settings:

- `OLLAMA_MODEL`: local chat model, default `llama3.1`
- `EMBEDDING_MODEL`: local embedding model
- `DOCUMENTS_DIR`: source PDF folder
- `CHROMA_DIR`: persistent vector database folder
- `CHUNK_SIZE` / `CHUNK_OVERLAP`: chunking behavior
- `RETRIEVER_K`: number of matching chunks to retrieve
- `MAX_HISTORY_MESSAGES`: recent conversation messages sent into prompts

## 12. Notes before production deployment

- This is a local-development baseline, not a hardened multi-user service. Keep it bound to localhost unless you deliberately configure authentication, TLS, network access controls, and rate limits.
- The prompt reduces hallucination risk but cannot guarantee perfect factuality. Evaluate answers against your documents.
- Conversation history is held in Streamlit session state and sent to the local backend; it is not saved in a server-side chat database.
- The current setup uses CPU embeddings for broad compatibility. If you have compatible hardware, configure the embedding device deliberately.
- The vector database contains extracted text from your PDFs. Protect `chroma_db/` and backups as you would the source documents.
''',
}