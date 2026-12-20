from contextlib import asynccontextmanager
from typing import Literal

from fastapi import FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field, field_validator
from backend.services.chat_service import ChatService

class ChatMessage(BaseModel):
    role: Literal["user", "assistant"]
    content: str = Field(min_length=1, max_length=8000)

class ChatRequest(BaseModel):
    message: str = Field(min_length=1, max_length=4000)
    history: list[ChatMessage] = Field(default_factory=list, max_length=100)

    @field_validator("message") # A Pydantic decorator that hooks this function directly to the message field of your data model. Whenever data is passed into the model, Pydantic automatically runs this check on message.
    @classmethod # Required by Pydantic v2. It tells Python that this validation happens on the class blueprint itself before an actual object instance is created.
    def message_must_not_be_blank(cls, value: str) -> str:
        if not value.strip():
            raise ValueError("Message must not be blank.")
        return value.strip()

class ChatResponse(BaseModel):
    answer: str

@asynccontextmanager
async def lifespan(app: FastAPI):
    # Load PDFs and open/build the vector database once at startup.
    app.state.chat_service = ChatService()
    yield
    app.state.chat_service = None

app = FastAPI(
    title="Local PDF AI Assistant",
    version="1.0.0",
    description="A local RAG assistant powered by Ollama, LangChain, and ChromaDB.",
    lifespan=lifespan,
)

# The UI calls the API from the same machine. Restrict this list further for deployment.
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:8501", "http://127.0.0.1:8501"], #trying it instead of 10.47.19.200
    allow_credentials=False,
    allow_methods=["POST", "GET"],
    allow_headers=["Content-Type"],
)

@app.get("/health")
def health(request: Request):
    service = getattr(request.app.state, "chat_service", None)
    return {"status": "ok" if service else "starting", "rag_ready": service is not None}

@app.post("/chat", response_model=ChatResponse)
def chat(payload: ChatRequest, request: Request):
    service = getattr(request.app.state, "chat_service", None)
    if service is None:
        raise HTTPException(status_code=503, detail="RAG service is not ready.")
    try:
        answer = service.answer(
            payload.message,
            [item.model_dump() for item in payload.history],
        )
        return ChatResponse(answer=answer)
    except FileNotFoundError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    except Exception as exc:
        # Avoid returning internal stack traces or secrets to the client.
        raise HTTPException(
            status_code=502,
            detail="The assistant could not generate a response. Check that Ollama is running, the model is installed, and the API logs for details.",
        ) from exc