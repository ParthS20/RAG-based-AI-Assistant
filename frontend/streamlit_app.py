import os
import requests
import streamlit as st

API_URL = os.getenv("ASSISTANT_API_URL", "http://127.0.0.1:8000")
CHAT_ENDPOINT = f"{API_URL.rstrip('/')}/chat"
MAX_HISTORY_MESSAGES = 12

st.set_page_config(page_title="Local AI Assistant", page_icon="💬", layout="centered")

st.title("💬 Local PDF AI Assistant")
st.caption("Ask questions about the PDFs configured on the server. Documents cannot be uploaded here.")

if "messages" not in st.session_state:
    st.session_state.messages = []

with st.sidebar:
    st.subheader("Conversation")
    if st.button("🗑️ Clear chat", use_container_width=True):
        st.session_state.messages = []
        st.rerun()
    st.caption("Your conversation is kept in this browser session.")

for item in st.session_state.messages:
    with st.chat_message(item["role"]):
        st.markdown(item["content"])

def send_message(message: str):
    message = message.strip()
    if not message:
        return
    prior_history = st.session_state.messages[-MAX_HISTORY_MESSAGES:]
    st.session_state.messages.append({"role": "user", "content": message})
    with st.chat_message("user"):
        st.markdown(message)

    with st.chat_message("assistant"):
        with st.spinner("Searching documents and thinking..."):
            try:
                response = requests.post(
                    CHAT_ENDPOINT,
                    json={"message": message, "history": prior_history},
                    timeout=(5, 180),
                )
                response.raise_for_status()
                answer = response.json().get("answer", "").strip()
                if not answer:
                    answer = "The assistant returned an empty response. Please try again."
            except requests.exceptions.Timeout:
                answer = "The request timed out. The local model may still be loading; please try again."
            except requests.exceptions.ConnectionError:
                answer = (
                    "Could not connect to the FastAPI backend. Make sure it is running at "
                    f"`{API_URL}`."
                )
            except requests.exceptions.HTTPError as exc:
                try:
                    detail = exc.response.json().get("detail", "Unknown API error")
                except Exception:
                    detail = "Unknown API error"
                answer = f"Backend error: {detail}"
            except (requests.exceptions.RequestException, ValueError):
                answer = "An unexpected communication error occurred. Check the backend logs."
        st.markdown(answer)
    st.session_state.messages.append({"role": "assistant", "content": answer})

with st.form("chat_form", clear_on_submit=True):
    prompt = st.text_input(
        "Message",
        placeholder="Ask about the leave policy, product documentation, etc.",
        label_visibility="collapsed",
    )
    submitted = st.form_submit_button("Send", use_container_width=True)

if submitted:
    send_message(prompt)