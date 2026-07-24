import os
from pathlib import Path

import streamlit as st
from dotenv import load_dotenv

from app_utils import build_or_load_pdf_index, require_login, render_sidebar, save_interaction

load_dotenv()
st.set_page_config(page_title="AI Insight Terminal", page_icon="🤖", layout="wide")
render_sidebar()

if not require_login():
    st.stop()


@st.cache_resource
def load_embeddings():
    from langchain_community.embeddings import HuggingFaceEmbeddings
    return HuggingFaceEmbeddings(model_name="sentence-transformers/all-MiniLM-L6-v2")


@st.cache_resource
def load_vector_db(uploaded_pdf_path=None):
    from langchain_community.vectorstores import FAISS
    embeddings = load_embeddings()
    index_path = build_or_load_pdf_index(uploaded_pdf_path, embeddings=embeddings)
    return FAISS.load_local(index_path, embeddings, allow_dangerous_deserialization=True)


@st.cache_resource
def load_llm():
    from langchain_groq import ChatGroq
    return ChatGroq(groq_api_key=os.getenv("GROQ_API_KEY"), model="llama-3.3-70b-versatile", temperature=0)


def ask_pdf(question, uploaded_pdf_path=None):
    from langchain_core.output_parsers import StrOutputParser
    from langchain_core.prompts import ChatPromptTemplate

    vector_db = load_vector_db(uploaded_pdf_path)
    retriever = vector_db.as_retriever(search_kwargs={"k": 4})
    docs = retriever.invoke(question)
    context = "\n\n".join([doc.page_content for doc in docs])

    prompt = ChatPromptTemplate.from_template("""
    You are a financial analyst. Use ONLY the context below to answer the question.
    If the answer is not available in the context, say "I could not find this information in the report."
    Context: {context}
    Question: {question}
    """)

    chain = prompt | load_llm() | StrOutputParser()
    answer = chain.invoke({"context": context, "question": question})
    return answer, docs


st.title("🤖 AI Research & Prompt Terminal")

selected_pdf_path = st.session_state.get("selected_pdf_path")
if not selected_pdf_path or not Path(selected_pdf_path).exists():
    st.warning("Please select a PDF from your history or upload one first. The RAG experience is based only on the selected document.")
    st.stop()

st.info(f"Using uploaded document: {Path(selected_pdf_path).name}")

chat_col, insight_col = st.columns([1.2, 0.8])

with chat_col:
    st.markdown("##### 💬 Query Engine Context")

    st.write("Suggested prompts:")
    sc1, sc2 = st.columns(2)
    preset_query = ""
    if sc1.button("📊 Summarize the key takeaways from the uploaded report", use_container_width=True):
        preset_query = "Summarize the key takeaways from the uploaded report."
    if sc2.button("⚠️ What are the major risks mentioned in the report?", use_container_width=True):
        preset_query = "What are the major risks mentioned in the report?"

    question = st.text_input("Ask anything about your financial report...", value=preset_query, placeholder="Enter a metric calculation inquiry...")

    if question:
        with st.spinner("Mining context vectors & synthesizing analysis..."):
            answer, docs = ask_pdf(question, uploaded_pdf_path=selected_pdf_path)
            st.markdown(f'<div style="background:white; padding:20px; border-radius:12px; border:1px solid #E2E8F0; margin-top:15px;"><b>Analysis Response:</b><br/><br/>{answer}</div>', unsafe_allow_html=True)
            save_interaction(
                st.session_state["user_email"],
                question,
                answer,
                document_name=Path(selected_pdf_path).name,
                page="AI Insights",
            )

            st.markdown("##### Source Ground-Truth Citations")
            for i, doc in enumerate(docs):
                page = doc.metadata.get("page", "Unknown")
                with st.expander(f"Context Fragment Block {i+1} | Page {page}"):
                    st.write(doc.page_content)

with insight_col:
    st.markdown("##### 💡 Strategic Priority Actions")
    st.markdown("""
    <div style="background:white; padding:16px; border-radius:12px; border:1px solid #E2E8F0; margin-bottom:12px;">
        <span style="background:#FEE2E2; color:#991B1B; padding:2px 8px; border-radius:99px; font-size:0.75rem; font-weight:600;">High Priority</span>
        <h6 style="margin:8px 0 4px 0;">Capital Allocation Shield</h6>
        <p style="font-size:0.85rem; color:#6B7280; margin:0;">Use the uploaded report to stress-test assumptions and prioritize mitigation actions.</p>
    </div>
    """, unsafe_allow_html=True)