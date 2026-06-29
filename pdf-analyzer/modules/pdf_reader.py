import fitz
import streamlit as st
import base64
import io
import os
from PIL import Image
from modules.database import save_document, log_activity, log_processing

UPLOAD_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)), "uploads")
os.makedirs(UPLOAD_DIR, exist_ok=True)


def save_uploaded_file(uploaded_file, user_id):
    filepath = os.path.join(UPLOAD_DIR, f"{user_id}_{uploaded_file.name}")
    with open(filepath, "wb") as f:
        f.write(uploaded_file.getbuffer())
    return filepath


def extract_text_from_pdf(filepath: str) -> str:
    doc = fitz.open(filepath)
    texts = []
    for page in doc:
        texts.append(page.get_text())
    doc.close()
    return "\n\n".join(texts)


def get_page_count(filepath: str) -> int:
    doc = fitz.open(filepath)
    count = doc.page_count
    doc.close()
    return count


def render_page_as_image(filepath: str, page_num: int = 0, zoom: float = 1.5) -> Image.Image:
    doc = fitz.open(filepath)
    page = doc[page_num]
    mat = fitz.Matrix(zoom, zoom)
    pix = page.get_pixmap(matrix=mat)
    img_bytes = pix.tobytes("png")
    doc.close()
    return Image.open(io.BytesIO(img_bytes))


def search_in_pdf(filepath: str, query: str):
    doc = fitz.open(filepath)
    results = []
    for page_num, page in enumerate(doc):
        instances = page.search_for(query)
        if instances:
            results.append({"page": page_num + 1, "count": len(instances)})
    doc.close()
    return results


def get_pdf_metadata(filepath: str) -> dict:
    doc = fitz.open(filepath)
    meta = doc.metadata or {}
    result = {
        "title": meta.get("title", ""),
        "author": meta.get("author", ""),
        "subject": meta.get("subject", ""),
        "creator": meta.get("creator", ""),
        "producer": meta.get("producer", ""),
        "creation_date": meta.get("creationDate", ""),
        "modification_date": meta.get("modDate", ""),
        "pages": doc.page_count,
        "encrypted": doc.is_encrypted,
    }
    doc.close()
    return result


def render_upload_section(user_id, username):
    st.markdown("## 📤 Upload PDF Documents")
    uploaded_files = st.file_uploader(
        "Drag & drop or click to upload PDF files",
        type=["pdf"],
        accept_multiple_files=True,
        help="Supports single or multiple PDFs"
    )
    if uploaded_files:
        progress = st.progress(0)
        results = []
        for i, uploaded_file in enumerate(uploaded_files):
            with st.spinner(f"Processing {uploaded_file.name}..."):
                filepath = save_uploaded_file(uploaded_file, user_id)
                page_count = get_page_count(filepath)
                file_size = os.path.getsize(filepath)
                text = extract_text_from_pdf(filepath)
                doc_id = save_document(
                    user_id=user_id,
                    filename=uploaded_file.name,
                    filepath=filepath,
                    page_count=page_count,
                    file_size=file_size,
                    extracted_text=text
                )
                log_activity(user_id, username, "upload", f"Uploaded {uploaded_file.name}")
                log_processing(doc_id, user_id, "upload")
                results.append({
                    "doc_id": doc_id,
                    "filename": uploaded_file.name,
                    "filepath": filepath,
                    "page_count": page_count,
                    "file_size": file_size,
                    "text": text
                })
                progress.progress((i + 1) / len(uploaded_files))

        st.success(f"✅ Successfully uploaded {len(results)} document(s)!")
        cols = st.columns(min(len(results), 3))
        for i, r in enumerate(results):
            with cols[i % 3]:
                st.metric("📄 " + r["filename"][:20], f"{r['page_count']} pages")
                size_kb = r["file_size"] / 1024
                st.caption(f"{size_kb:.1f} KB")

        if results:
            latest = results[-1]
            st.session_state.current_doc = latest["filepath"]
            st.session_state.current_text = latest["text"]
            st.session_state.current_doc_id = latest["doc_id"]
            st.session_state.current_filename = latest["filename"]

        return results
    return []


def render_pdf_reader():
    st.markdown("## 📖 PDF Reader")
    if "current_doc" not in st.session_state or not st.session_state.current_doc:
        st.info("📂 Please upload a PDF document first from the **Upload** section.")
        return

    filepath = st.session_state.current_doc
    if not os.path.exists(filepath):
        st.error("Document file not found. Please re-upload.")
        return

    page_count = get_page_count(filepath)

    col1, col2, col3 = st.columns([2, 2, 2])
    with col1:
        page_num = st.number_input("Page", min_value=1, max_value=page_count, value=1) - 1
    with col2:
        zoom = st.slider("Zoom", min_value=0.5, max_value=3.0, value=1.5, step=0.25)
    with col3:
        search_query = st.text_input("🔍 Search text", placeholder="Enter text to search...")

    if search_query:
        results = search_in_pdf(filepath, search_query)
        if results:
            st.success(f"Found '{search_query}' on {len(results)} page(s): " +
                       ", ".join([f"p.{r['page']}({r['count']})" for r in results]))
        else:
            st.warning(f"No results found for '{search_query}'")

    img = render_page_as_image(filepath, page_num, zoom)
    st.image(img, caption=f"Page {page_num + 1} of {page_count}", use_container_width=True)

    with st.expander("📝 Extracted Text — This Page"):
        doc = fitz.open(filepath)
        page_text = doc[page_num].get_text()
        doc.close()
        st.text_area("", value=page_text, height=300, label_visibility="collapsed")

    with st.expander("🔖 Document Metadata"):
        meta = get_pdf_metadata(filepath)
        for k, v in meta.items():
            if v:
                st.text(f"{k.replace('_', ' ').title()}: {v}")
