from pathlib import Path
from typing import Optional
import json
import re
import os
import hashlib
import hmac
from datetime import datetime
from uuid import uuid4

from pypdf import PdfReader

HISTORY_FILE = Path("data") / "history.json"


def _ensure_history_file() -> Path:
    HISTORY_FILE.parent.mkdir(parents=True, exist_ok=True)
    if not HISTORY_FILE.exists():
        HISTORY_FILE.write_text("[]", encoding="utf-8")
    return HISTORY_FILE


def _load_history() -> list[dict]:
    history_path = _ensure_history_file()
    try:
        return json.loads(history_path.read_text(encoding="utf-8"))
    except json.JSONDecodeError:
        return []


USERS_FILE = Path("data") / "users.json"
INTERACTIONS_FILE = Path("data") / "interaction_history.json"


def _save_history(history: list[dict]) -> None:
    history_path = _ensure_history_file()
    history_path.write_text(json.dumps(history, indent=2), encoding="utf-8")


def _ensure_json_file(path: Path, default):
    path.parent.mkdir(parents=True, exist_ok=True)
    if not path.exists():
        path.write_text(json.dumps(default, indent=2), encoding="utf-8")
    return path


def _load_json(path: Path, default):
    path = _ensure_json_file(path, default)
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError:
        return default


def _save_json(path: Path, data) -> None:
    _ensure_json_file(path, data if data is not None else [])
    path.write_text(json.dumps(data, indent=2), encoding="utf-8")


def sanitize_email(email: str) -> str:
    return re.sub(r"[^a-zA-Z0-9@._+-]", "_", email.strip().lower())


def _hash_password(password: str) -> str:
    salt = os.urandom(16)
    hashed = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, 100000)
    return salt.hex() + ":" + hashed.hex()


def _verify_password(password: str, stored: str) -> bool:
    try:
        salt_hex, hashed_hex = stored.split(":")
    except ValueError:
        return False
    salt = bytes.fromhex(salt_hex)
    expected = bytes.fromhex(hashed_hex)
    actual = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, 100000)
    return hmac.compare_digest(actual, expected)


def register_user(email: str, password: str, username: Optional[str] = None) -> dict:
    email = email.strip().lower()
    users = _load_json(USERS_FILE, [])
    if any(user.get("email") == email for user in users):
        raise ValueError("A user with that email already exists.")
    if not username:
        username = email.split("@")[0]
    user_record = {
        "email": email,
        "username": username.strip(),
        "password_hash": _hash_password(password),
        "created_at": datetime.utcnow().isoformat() + "Z",
    }
    users.append(user_record)
    _save_json(USERS_FILE, users)
    return user_record


def reset_password(email: str, new_password: str) -> dict:
    email = email.strip().lower()
    users = _load_json(USERS_FILE, [])
    for user in users:
        if user.get("email") == email:
            user["password_hash"] = _hash_password(new_password)
            _save_json(USERS_FILE, users)
            return user
    raise ValueError("No user found with that email.")


def authenticate_user(email: str, password: str) -> bool:
    user = get_user_by_email(email)
    if not user:
        return False
    return _verify_password(password, user.get("password_hash", ""))


def get_user_by_email(email: str) -> Optional[dict]:
    email = email.strip().lower()
    users = _load_json(USERS_FILE, [])
    return next((user for user in users if user.get("email") == email), None)


def save_interaction(email: str, prompt: str, response: str, document_name: str | None = None, page: str = "AI Insights") -> dict:
    email = email.strip().lower()
    interactions = _load_json(INTERACTIONS_FILE, [])
    record = {
        "id": str(uuid4()),
        "email": email,
        "page": page,
        "document_name": document_name,
        "prompt": prompt,
        "response": response,
        "timestamp": datetime.utcnow().isoformat() + "Z",
    }
    interactions.append(record)
    _save_json(INTERACTIONS_FILE, interactions)
    return record


def get_user_interactions(email: str) -> list[dict]:
    email = email.strip().lower()
    interactions = [item for item in _load_json(INTERACTIONS_FILE, []) if item.get("email") == email]
    return sorted(interactions, key=lambda item: item.get("timestamp", ""), reverse=True)


def logout_user() -> None:
    import streamlit as st
    for key in ["user_email", "authenticated", "selected_pdf_path", "selected_pdf_id", "uploaded_pdf_name"]:
        if key in st.session_state:
            del st.session_state[key]
    st.rerun()


def require_login() -> bool:
    import streamlit as st
    if not st.session_state.get("authenticated") or not st.session_state.get("user_email"):
        st.warning("Please login or sign up using the sidebar first.")
        return False
    return True


def render_sidebar(active_page: str | None = None) -> None:
    import streamlit as st
    st.sidebar.title("App Menu")
    authenticated = st.session_state.get("authenticated") and st.session_state.get("user_email")

    if authenticated:
        st.sidebar.success(f"Logged in as {st.session_state['user_email']}")
        if st.sidebar.button("Logout"):
            logout_user()
            st.experimental_rerun()
    else:
        st.sidebar.info("Sign in on the Home page to access your uploaded reports and AI analysis.")

    st.sidebar.markdown("---")
    st.sidebar.markdown(
        """
        <div style='margin-bottom: 0.75rem;'>
            <span style='font-size: 1rem; font-weight: 700; color: #111827;'>AI Financial Report Analyser</span>
        </div>
        """,
        unsafe_allow_html=True,
    )
    st.sidebar.subheader("Navigation")
    st.sidebar.page_link("Home.py", label="🏠 Home", use_container_width=True)
    st.sidebar.page_link(
        "pages/Upload_Report.py",
        label="📤 Upload Report",
        disabled=not authenticated,
        use_container_width=True,
    )
    st.sidebar.page_link(
        "pages/Dashboard.py",
        label="📈 Dashboard",
        disabled=not authenticated,
        use_container_width=True,
    )
    st.sidebar.page_link(
        "pages/AI_Insights.py",
        label="🤖 AI Insights",
        disabled=not authenticated,
        use_container_width=True,
    )
    st.sidebar.page_link(
        "pages/Compare_Reports.py",
        label="🧾 Compare Results",
        disabled=not authenticated,
        use_container_width=True,
    )
    st.sidebar.page_link(
        "pages/Risk_Assessment.py",
        label="⚠️ Risk Assessment",
        disabled=not authenticated,
        use_container_width=True,
    )
    st.sidebar.page_link(
        "pages/History.py",
        label="🕘 History",
        disabled=not authenticated,
        use_container_width=True,
    )


def get_user_history(email: str) -> list[dict]:
    email = email.strip().lower()
    history = [item for item in _load_history() if item.get("email") == email]
    return sorted(history, key=lambda item: item.get("uploaded_at", ""), reverse=True)


def save_user_history(email: str, pdf_path: str, original_name: str) -> dict:
    email = email.strip().lower()
    pdf_path = str(pdf_path)
    pdf_info = extract_pdf_info(pdf_path)
    record = {
        "id": str(uuid4()),
        "email": email,
        "name": original_name,
        "path": pdf_path,
        "uploaded_at": datetime.utcnow().isoformat(),
        "size": pdf_info["size"],
        "pages": pdf_info["pages"],
    }
    history = _load_history()
    history.append(record)
    _save_history(history)
    return record


def extract_pdf_info(pdf_path: str) -> dict:
    p = Path(pdf_path)
    reader = PdfReader(str(p))
    return {
        "size": p.stat().st_size,
        "pages": len(reader.pages),
    }


def resolve_pdf_source(uploaded_file_path: Optional[str], default_index_path: str = "financial_index") -> str:
    """Return the preferred document/index source for the RAG flow."""
    if uploaded_file_path and Path(uploaded_file_path).exists():
        return uploaded_file_path
    raise FileNotFoundError("Please upload a PDF report before running the analysis.")


def get_pdf_record(email: str, pdf_id: str) -> Optional[dict]:
    email = email.strip().lower()
    history = _load_history()
    for item in history:
        if item.get("email") == email and item.get("id") == pdf_id:
            return item
    return None


def save_uploaded_pdf(uploaded_file, user_email: str, destination_dir: str = "uploads") -> str:
    """Persist an uploaded PDF to disk under the user's folder and return its absolute path."""
    safe_email = sanitize_email(user_email)
    upload_dir = Path(destination_dir) / safe_email
    upload_dir.mkdir(parents=True, exist_ok=True)
    timestamp = datetime.utcnow().strftime("%Y%m%d%H%M%S")
    destination = upload_dir / f"{timestamp}_{Path(uploaded_file.name).name}"
    with destination.open("wb") as handle:
        handle.write(uploaded_file.getbuffer())
    return str(destination)


def extract_pdf_text(pdf_path: str) -> str:
    """Extract text from a PDF so it can be indexed for retrieval."""
    reader = PdfReader(pdf_path)
    pages = [page.extract_text() or "" for page in reader.pages]
    return "\n\n".join(page for page in pages if page)


def build_or_load_pdf_index(uploaded_file_path: Optional[str], default_index_path: str = "financial_index", embeddings=None):
    """Build a temporary FAISS index from the uploaded PDF."""
    from langchain_community.embeddings import HuggingFaceEmbeddings
    from langchain_community.vectorstores import FAISS
    from langchain_text_splitters import RecursiveCharacterTextSplitter

    source_path = resolve_pdf_source(uploaded_file_path, default_index_path)
    index_dir = Path("uploads") / f"{Path(source_path).stem}_index"
    index_dir.mkdir(parents=True, exist_ok=True)
    if not (index_dir / "index.faiss").exists():
        if embeddings is None:
            embeddings = HuggingFaceEmbeddings(model_name="sentence-transformers/all-MiniLM-L6-v2")

        text = extract_pdf_text(source_path)
        if not text.strip():
            raise ValueError("No extractable text found in the uploaded PDF.")

        splitter = RecursiveCharacterTextSplitter(chunk_size=900, chunk_overlap=120)
        chunks = splitter.split_text(text)
        vector_db = FAISS.from_texts(chunks, embeddings)
        vector_db.save_local(str(index_dir))
    return str(index_dir)
