import streamlit as st
import os

from langchain_community.llms import Ollama
from langchain_community.vectorstores import Chroma
from langchain_community.embeddings import OllamaEmbeddings
from langchain_community.document_loaders import PyPDFLoader
from langchain_text_splitters import RecursiveCharacterTextSplitter

# ---------------------------
# 🔹 LLM + DB
# ---------------------------
llm = Ollama(model="llama3.2:3b")

embeddings = OllamaEmbeddings(model="nomic-embed-text")

db = Chroma(
    persist_directory="storage/chroma_db",
    embedding_function=embeddings
)

# ---------------------------
# 🔹 Functions
# ---------------------------
def retrieve_docs(query):
    return db.similarity_search(query, k=4)

def save_note(text):
    os.makedirs("storage/notes", exist_ok=True)
    file_path = os.path.abspath("storage/notes/notes.md")

    with open(file_path, "a", encoding="utf-8") as f:
        f.write(text + "\n\n")

    return file_path

# ---------------------------
# 🔹 Page Config
# ---------------------------
st.set_page_config(layout="wide")

# ---------------------------
# 🔹 Layout
# ---------------------------
col1, col2, col3 = st.columns([1, 2, 1])

# ---------------------------
# 🔹 LEFT PANEL
# ---------------------------
with col1:
    st.title("📄 Upload PDFs")

    uploaded_files = st.file_uploader(
        "Upload PDF files",
        type=["pdf"],
        accept_multiple_files=True
    )

    if st.button("🧹 Clear Chat"):
        st.session_state.messages = []

    st.checkbox("🌐 Enable Web Search")

    if uploaded_files:
        for file in uploaded_files:
            os.makedirs("storage/uploads", exist_ok=True)
            path = os.path.join("storage/uploads", file.name)

            with open(path, "wb") as f:
                f.write(file.getbuffer())

            loader = PyPDFLoader(path)
            docs = loader.load()

            splitter = RecursiveCharacterTextSplitter(
                chunk_size=1000,
                chunk_overlap=200
            )

            chunks = splitter.split_documents(docs)
            db.add_documents(chunks)

            st.success(f"{file.name} processed!")

# ---------------------------
# 🔹 CENTER PANEL
# ---------------------------
with col2:
    st.title("💬 Chat with Documents")

    if "messages" not in st.session_state:
        st.session_state.messages = []

    # Show chat history
    for msg in st.session_state.messages:
        st.chat_message(msg["role"]).write(msg["content"])

    user_input = st.chat_input("Ask something...")

    if user_input:
        st.chat_message("user").write(user_input)

        docs = retrieve_docs(user_input)
        context = "\n".join([doc.page_content for doc in docs])

        prompt = f"""
        Answer ONLY from the context below.
        If not found, say "I don't know".

        Context:
        {context}

        Question: {user_input}
        """

        response = llm.invoke(prompt)

        st.chat_message("assistant").write(response)

        # Store response for saving
        st.session_state.last_response = response

        # Save chat history
        st.session_state.messages.append({"role": "user", "content": user_input})
        st.session_state.messages.append({"role": "assistant", "content": response})

    # 🔥 SAVE BUTTON OUTSIDE (IMPORTANT FIX)
    if "last_response" in st.session_state:
        if st.button("💾 Save this response", key="save_btn"):
            file_path = save_note(st.session_state.last_response)
            st.success(f"Saved to: {file_path}")
            st.rerun()

# ---------------------------
# 🔹 RIGHT PANEL
# ---------------------------
with col3:
    st.title("📁 Saved Notes")

    file_path = os.path.abspath("storage/notes/notes.md")

    if os.path.exists(file_path):
        with open(file_path, "r", encoding="utf-8") as f:
            content = f.read()

        if content.strip():
            st.text_area("Notes", content, height=300)

            with open(file_path, "rb") as f:
                st.download_button(
                    "⬇ Download All Notes",
                    f,
                    file_name="notes.md"
                )
        else:
            st.write("No notes yet")
    else:
        st.write("No notes yet")