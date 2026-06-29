import streamlit as st
import fitz
import io
import os
from PIL import Image

try:
    import pytesseract
    import cv2
    import numpy as np
    OCR_AVAILABLE = True
except ImportError:
    OCR_AVAILABLE = False


def preprocess_image_for_ocr(pil_image: Image.Image) -> Image.Image:
    if not OCR_AVAILABLE:
        return pil_image
    img_array = np.array(pil_image.convert("RGB"))
    gray = cv2.cvtColor(img_array, cv2.COLOR_RGB2GRAY)
    denoised = cv2.fastNlMeansDenoising(gray, h=10)
    _, binary = cv2.threshold(denoised, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
    kernel = np.ones((1, 1), np.uint8)
    processed = cv2.morphologyEx(binary, cv2.MORPH_CLOSE, kernel)
    return Image.fromarray(processed)


def extract_text_with_ocr(pil_image: Image.Image, lang: str = "eng") -> str:
    if not OCR_AVAILABLE:
        return "[OCR not available — pytesseract/OpenCV not installed]"
    try:
        processed = preprocess_image_for_ocr(pil_image)
        custom_config = r"--oem 3 --psm 6"
        text = pytesseract.image_to_string(processed, lang=lang, config=custom_config)
        return text.strip()
    except Exception as e:
        return f"[OCR Error: {str(e)}]"


def ocr_pdf_page(filepath: str, page_num: int = 0, lang: str = "eng", zoom: float = 2.0) -> str:
    doc = fitz.open(filepath)
    page = doc[page_num]
    mat = fitz.Matrix(zoom, zoom)
    pix = page.get_pixmap(matrix=mat)
    img_bytes = pix.tobytes("png")
    doc.close()
    pil_image = Image.open(io.BytesIO(img_bytes))
    return extract_text_with_ocr(pil_image, lang)


def ocr_full_pdf(filepath: str, lang: str = "eng", zoom: float = 2.0, progress_cb=None) -> str:
    doc = fitz.open(filepath)
    page_count = doc.page_count
    all_text = []
    for i in range(page_count):
        page = doc[i]
        mat = fitz.Matrix(zoom, zoom)
        pix = page.get_pixmap(matrix=mat)
        img_bytes = pix.tobytes("png")
        pil_image = Image.open(io.BytesIO(img_bytes))
        text = extract_text_with_ocr(pil_image, lang)
        all_text.append(f"--- Page {i+1} ---\n{text}")
        if progress_cb:
            progress_cb((i + 1) / page_count)
    doc.close()
    return "\n\n".join(all_text)


OCR_LANGUAGES = {
    "English": "eng",
    "Hindi": "hin",
    "French": "fra",
    "German": "deu",
    "Spanish": "spa",
    "Chinese (Simplified)": "chi_sim",
    "Arabic": "ara",
    "Japanese": "jpn",
}


def render_ocr_section():
    st.markdown("## 🔍 OCR — Optical Character Recognition")

    if not OCR_AVAILABLE:
        st.warning(
            "⚠️ OCR libraries (pytesseract / OpenCV) are not installed. "
            "Install them to enable OCR for scanned PDFs.\n\n"
            "Run: `pip install pytesseract opencv-python-headless` and install Tesseract system package."
        )
        st.info("Text-based PDF extraction still works via the PDF Reader.")
        if "current_text" in st.session_state and st.session_state.current_text:
            st.markdown("### 📝 Extracted Text (PyMuPDF)")
            preview = st.session_state.current_text[:3000]
            if len(st.session_state.current_text) > 3000:
                preview += "..."
            st.text_area("", value=preview, height=300, label_visibility="collapsed")
        return

    if "current_doc" not in st.session_state or not st.session_state.current_doc:
        st.info("📂 Please upload a PDF document first.")
        return

    filepath = st.session_state.current_doc
    doc = fitz.open(filepath)
    page_count = doc.page_count
    doc.close()

    col1, col2, col3 = st.columns(3)
    with col1:
        mode = st.selectbox("Mode", ["Single Page", "Full Document"])
    with col2:
        lang_name = st.selectbox("Language", list(OCR_LANGUAGES.keys()))
        lang = OCR_LANGUAGES[lang_name]
    with col3:
        zoom = st.selectbox("Resolution", [1.5, 2.0, 2.5, 3.0], index=1)

    page_num = 0
    if mode == "Single Page":
        page_num = st.slider("Page Number", 1, page_count, 1) - 1

    with st.expander("🛠 Preprocessing Options"):
        st.info("Preprocessing: grayscale → denoise → threshold (Otsu) → morphological close")
        show_preview = st.checkbox("Show preprocessed image preview", value=False)

    if st.button("🔍 Run OCR", type="primary", use_container_width=True):
        with st.spinner("Running OCR — this may take a moment..."):
            if mode == "Single Page":
                text = ocr_pdf_page(filepath, page_num, lang, zoom)
                if show_preview:
                    fitz_doc = fitz.open(filepath)
                    pg = fitz_doc[page_num]
                    mat = fitz.Matrix(zoom, zoom)
                    pix = pg.get_pixmap(matrix=mat)
                    img = Image.open(io.BytesIO(pix.tobytes("png")))
                    fitz_doc.close()
                    processed = preprocess_image_for_ocr(img)
                    col_a, col_b = st.columns(2)
                    with col_a:
                        st.image(img, caption="Original", use_container_width=True)
                    with col_b:
                        st.image(processed, caption="Preprocessed", use_container_width=True)
            else:
                progress = st.progress(0)
                text = ocr_full_pdf(filepath, lang, zoom, progress_cb=lambda p: progress.progress(p))

            st.session_state.ocr_text = text

        st.success("✅ OCR completed!")

    if "ocr_text" in st.session_state and st.session_state.ocr_text:
        st.markdown("### 📄 OCR Result")
        st.text_area("", value=st.session_state.ocr_text, height=400, label_visibility="collapsed")
        col1, col2 = st.columns(2)
        with col1:
            st.download_button(
                "⬇️ Download as TXT",
                data=st.session_state.ocr_text,
                file_name="ocr_result.txt",
                mime="text/plain",
                use_container_width=True
            )
        with col2:
            word_count = len(st.session_state.ocr_text.split())
            char_count = len(st.session_state.ocr_text)
            st.metric("Words / Characters", f"{word_count} / {char_count}")
