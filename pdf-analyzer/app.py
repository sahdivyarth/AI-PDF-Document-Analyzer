import os
import sys
import streamlit as st

sys.path.insert(0, os.path.dirname(__file__))

from modules.database import init_db
from modules.auth import render_login_page, logout, require_admin

st.set_page_config(
    page_title="AI PDF Document Analyzer",
    page_icon="📄",
    layout="wide",
    initial_sidebar_state="expanded",
)

init_db()

if "authenticated" not in st.session_state:
    st.session_state.authenticated = False
if "user" not in st.session_state:
    st.session_state.user = None
if "current_doc" not in st.session_state:
    st.session_state.current_doc = None
if "current_text" not in st.session_state:
    st.session_state.current_text = None
if "chat_history" not in st.session_state:
    st.session_state.chat_history = []

if not st.session_state.authenticated:
    st.markdown("""
    <div style='text-align: center; padding: 2rem 0 1rem 0;'>
        <h1>📄 AI PDF Document Analyzer</h1>
        <p style='font-size: 1.1rem; opacity: 0.7;'>
            Upload • Analyze • Translate • Extract • Compare • Export
        </p>
    </div>
    """, unsafe_allow_html=True)

    col1, col2, col3 = st.columns([1, 2, 1])
    with col2:
        render_login_page()

    st.markdown("---")
    with st.expander("✨ Features"):
        features = [
            ("📤", "Upload", "Single or multiple PDFs with progress tracking"),
            ("📖", "PDF Reader", "Page viewer with zoom and text search"),
            ("🔍", "OCR", "Extract text from scanned PDFs using Tesseract"),
            ("🌐", "Translation", "Translate between English, Hindi, and 10+ languages"),
            ("🧠", "AI Analysis", "Classify documents and extract metadata"),
            ("📋", "AI Summary", "Executive summaries, key points, dates, names"),
            ("💬", "Q&A Chat", "Ask questions about your document"),
            ("📊", "Extraction", "Names, emails, phones, dates, organizations, tables"),
            ("⚖️", "Comparison", "Compare two PDFs with similarity score and diff"),
            ("📤", "Export", "Download as PDF, DOCX, TXT, or JSON"),
        ]
        cols = st.columns(2)
        for i, (icon, name, desc) in enumerate(features):
            with cols[i % 2]:
                st.markdown(f"**{icon} {name}** — {desc}")
    st.stop()

user = st.session_state.user
is_admin = user.get("role") == "admin"

with st.sidebar:
    st.markdown(f"### 📄 AI PDF Analyzer")
    st.markdown(f"👤 **{user['username']}** {'🛡️' if is_admin else ''}")
    st.markdown("---")

    pages = {
        "📤 Upload PDF": "upload",
        "📖 PDF Reader": "reader",
        "🔍 OCR Processing": "ocr",
        "🌐 AI Translation": "translation",
        "🧠 Document Analysis": "analysis",
        "📋 AI Summary": "summary",
        "💬 Q&A Chat": "qa",
        "📊 Info Extraction": "extraction",
        "⚖️ PDF Comparison": "comparison",
        "📤 Export": "export",
    }
    if is_admin:
        pages["🛡️ Admin Dashboard"] = "admin"

    if "current_page" not in st.session_state:
        st.session_state.current_page = "upload"

    for label, key in pages.items():
        if st.button(label, use_container_width=True,
                     type="primary" if st.session_state.current_page == key else "secondary"):
            st.session_state.current_page = key
            st.rerun()

    st.markdown("---")

    if st.session_state.current_doc:
        fname = st.session_state.get("current_filename", "document")
        st.success(f"📄 **Active:** {fname[:22]}{'...' if len(fname) > 22 else ''}")
    else:
        st.info("No document loaded")

    st.markdown("---")
    if st.button("🚪 Sign Out", use_container_width=True):
        logout()

page = st.session_state.current_page

if page == "upload":
    from modules.pdf_reader import render_upload_section
    results = render_upload_section(user["id"], user["username"])

elif page == "reader":
    from modules.pdf_reader import render_pdf_reader
    render_pdf_reader()

elif page == "ocr":
    from modules.ocr import render_ocr_section
    render_ocr_section()

elif page == "translation":
    from modules.translation import render_translation_section
    render_translation_section()

elif page == "analysis":
    from modules.ai_analysis import render_document_analysis
    render_document_analysis()

elif page == "summary":
    from modules.ai_analysis import render_ai_summary
    render_ai_summary()

elif page == "qa":
    from modules.ai_analysis import render_qa_chat
    render_qa_chat()

elif page == "extraction":
    from modules.extraction import render_extraction_section
    render_extraction_section()

elif page == "comparison":
    from modules.comparison import render_comparison_section
    render_comparison_section(user["id"])

elif page == "export":
    from modules.export_utils import render_export_section
    render_export_section()

elif page == "admin":
    if is_admin:
        from modules.admin import render_admin_dashboard
        render_admin_dashboard()
    else:
        st.error("Access denied. Admin privileges required.")
