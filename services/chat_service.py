from langchain_core.documents import Document
from backend.config import MAX_HISTORY_MESSAGES
from backend.rag.chain import get_llm, make_answer_chain, make_query_rewriter
from backend.rag.vectorstore import build_or_load_vectorstore
from backend.rag.retriever import get_retriever

class ChatService:
    def __init__(self):
        self.vectorstore = build_or_load_vectorstore()
        self.retriever = get_retriever(self.vectorstore)
        self.llm = get_llm()
        self.query_rewriter = make_query_rewriter(self.llm)
        self.answer_chain = make_answer_chain(self.llm)

    @staticmethod
    def _history_text(history: list[dict[str, str]]) -> str:
        recent = history[-MAX_HISTORY_MESSAGES:]
        if not recent:
            return "(no prior conversation)"
        return "\n".join(
            f"{'User' if item['role'] == 'user' else 'Assistant'}: {item['content']}"
            for item in recent
        )

    @staticmethod
    def _format_docs(docs: list[Document]) -> str:
        if not docs:
            return "(No relevant passages were retrieved.)"
        parts = []
        for doc in docs:
            source = doc.metadata.get("source", "unknown PDF")
            page = doc.metadata.get("page")
            page_label = f", page {int(page) + 1}" if isinstance(page, int) else ""
            parts.append(f"[Source: {source}{page_label}]\n{doc.page_content}")
        return "\n\n---\n\n".join(parts)

    def answer(self, message: str, history: list[dict[str, str]]) -> str:
        history_text = self._history_text(history)
        rewrite = self.query_rewriter.invoke({
            "history": history_text,
            "message": message,
        })
        standalone_query = str(rewrite.content).strip() or message

        docs = self.retriever.invoke(standalone_query)
        # If no relevant chunks were returned, let the strict prompt produce the required fallback.
        context = self._format_docs(docs)
        result = self.answer_chain.invoke({
            "context": context,
            "history": history_text,
            "question": message,
        })
        answer = str(result.content).strip()
        return answer or "I could not find this information in the provided documents."