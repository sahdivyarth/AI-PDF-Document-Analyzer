import os
import json
import io
import streamlit as st
from datetime import datetime

EXPORT_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)), "exports")
os.makedirs(EXPORT_DIR, exist_ok=True)


def export_as_txt(text: str, filename: str = "document") -> bytes:
    return text.encode("utf-8")


def export_as_json(data: dict) -> bytes:
    return json.dumps(data, indent=2, ensure_ascii=False).encode("utf-8")


def export_as_docx(text: str, title: str = "Document") -> bytes:
    try:
        from docx import Document
        from docx.shared import Pt, Inches
        from docx.enum.text import WD_ALIGN_PARAGRAPH

        doc = Document()
        doc.core_properties.title = title
        doc.core_properties.author = "AI PDF Analyzer"

        style = doc.styles['Normal']
        style.font.name = 'Calibri'
        style.font.size = Pt(11)

        heading = doc.add_heading(title, level=1)
        heading.alignment = WD_ALIGN_PARAGRAPH.CENTER

        doc.add_paragraph(f"Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        doc.add_paragraph("=" * 60)

        for para_text in text.split("\n\n"):
            para_text = para_text.strip()
            if para_text:
                if para_text.startswith("---") and para_text.endswith("---"):
                    doc.add_heading(para_text.strip("-").strip(), level=2)
                elif para_text.startswith("# "):
                    doc.add_heading(para_text[2:], level=1)
                elif para_text.startswith("## "):
                    doc.add_heading(para_text[3:], level=2)
                elif para_text.startswith("### "):
                    doc.add_heading(para_text[4:], level=3)
                else:
                    doc.add_paragraph(para_text)

        buf = io.BytesIO()
        doc.save(buf)
        return buf.getvalue()
    except ImportError:
        return (f"python-docx not installed.\n\n{text}").encode("utf-8")


def export_as_pdf(text: str, title: str = "Document") -> bytes:
    try:
        from reportlab.lib.pagesizes import letter
        from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
        from reportlab.lib.units import inch
        from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer
        from reportlab.lib.enums import TA_LEFT, TA_CENTER

        buf = io.BytesIO()
        doc = SimpleDocTemplate(
            buf,
            pagesize=letter,
            rightMargin=inch,
            leftMargin=inch,
            topMargin=inch,
            bottomMargin=inch,
        )

        styles = getSampleStyleSheet()
        title_style = ParagraphStyle(
            'CustomTitle', parent=styles['Title'],
            fontSize=18, spaceAfter=12, alignment=TA_CENTER
        )
        body_style = ParagraphStyle(
            'CustomBody', parent=styles['Normal'],
            fontSize=10, spaceAfter=6, leading=14
        )

        story = []
        story.append(Paragraph(title, title_style))
        story.append(Spacer(1, 0.2 * inch))
        story.append(Paragraph(f"Generated: {datetime.now().strftime('%Y-%m-%d %H:%M')}", styles['Normal']))
        story.append(Spacer(1, 0.3 * inch))

        for line in text.split("\n"):
            line = line.strip()
            if not line:
                story.append(Spacer(1, 0.1 * inch))
            else:
                safe_line = line.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
                story.append(Paragraph(safe_line, body_style))

        doc.build(story)
        return buf.getvalue()
    except ImportError:
        return export_as_txt(text)


def render_export_section():
    st.markdown("## 📤 Export Documents")

    if "current_text" not in st.session_state or not st.session_state.current_text:
        st.info("📂 Please upload a PDF document first.")
        return

    text = st.session_state.current_text
    filename = st.session_state.get("current_filename", "document").replace(".pdf", "")

    st.markdown(f"**Document:** `{filename}`  |  **Characters:** {len(text):,}  |  **Words:** {len(text.split()):,}")

    st.markdown("### 📋 Content to Export")
    export_content_choice = st.radio(
        "Choose content:",
        ["Full extracted text", "OCR result (if available)", "Summary (if generated)", "Custom text"],
        horizontal=True
    )

    if export_content_choice == "Full extracted text":
        export_text = text
    elif export_content_choice == "OCR result (if available)":
        export_text = st.session_state.get("ocr_text", text)
    elif export_content_choice == "Summary (if generated)":
        for mode in ["executive", "key_points", "dates", "names", "action_items"]:
            if f"summary_{mode}" in st.session_state:
                export_text = st.session_state[f"summary_{mode}"]
                break
        else:
            export_text = text
    else:
        export_text = st.text_area("Enter custom text:", value=text[:2000], height=200)

    st.markdown("### 📁 Export Formats")
    col1, col2, col3, col4 = st.columns(4)

    with col1:
        st.download_button(
            "📝 TXT",
            data=export_as_txt(export_text),
            file_name=f"{filename}.txt",
            mime="text/plain",
            use_container_width=True,
            type="primary"
        )

    with col2:
        json_data = {
            "filename": filename,
            "export_date": datetime.now().isoformat(),
            "text": export_text,
            "word_count": len(export_text.split()),
            "char_count": len(export_text),
        }
        if "doc_classification" in st.session_state:
            json_data["classification"] = st.session_state.doc_classification
        if "extraction_results" in st.session_state:
            json_data["extracted_info"] = st.session_state.extraction_results
        st.download_button(
            "📊 JSON",
            data=export_as_json(json_data),
            file_name=f"{filename}.json",
            mime="application/json",
            use_container_width=True,
            type="primary"
        )

    with col3:
        with st.spinner("Generating DOCX...") if False else st.empty():
            pass
        docx_bytes = export_as_docx(export_text, filename)
        st.download_button(
            "📘 DOCX",
            data=docx_bytes,
            file_name=f"{filename}.docx",
            mime="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
            use_container_width=True,
            type="primary"
        )

    with col4:
        pdf_bytes = export_as_pdf(export_text, filename)
        st.download_button(
            "📕 PDF",
            data=pdf_bytes,
            file_name=f"{filename}_export.pdf",
            mime="application/pdf",
            use_container_width=True,
            type="primary"
        )

    if "translated_text" in st.session_state and st.session_state.translated_text:
        st.markdown("### 🌐 Export Translation")
        langs = st.session_state.get("translation_langs", ("", ""))
        st.download_button(
            f"⬇️ Download Translation ({langs[0]} → {langs[1]})",
            data=st.session_state.translated_text.encode("utf-8"),
            file_name=f"{filename}_translated.txt",
            mime="text/plain",
            use_container_width=True
        )

    if "extraction_results" in st.session_state and st.session_state.extraction_results:
        st.markdown("### 📊 Export Extracted Data")
        st.download_button(
            "⬇️ Download Extracted Info (JSON)",
            data=export_as_json(st.session_state.extraction_results),
            file_name=f"{filename}_extracted.json",
            mime="application/json",
            use_container_width=True
        )
