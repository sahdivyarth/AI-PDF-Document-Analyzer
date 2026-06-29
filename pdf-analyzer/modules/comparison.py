import os
import io
import difflib
import streamlit as st
from openai import OpenAI
import fitz
from PIL import Image

client = OpenAI(api_key=os.environ.get("OPENAI_API_KEY"))
MODEL = "gpt-4o-mini"
UPLOAD_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)), "uploads")
os.makedirs(UPLOAD_DIR, exist_ok=True)


def extract_text(filepath: str) -> str:
    doc = fitz.open(filepath)
    text = "\n\n".join(page.get_text() for page in doc)
    doc.close()
    return text


def compute_similarity(text1: str, text2: str) -> float:
    sm = difflib.SequenceMatcher(None, text1.split(), text2.split())
    return sm.ratio()


def get_text_diff(text1: str, text2: str):
    lines1 = text1.splitlines()
    lines2 = text2.splitlines()
    diff = list(difflib.unified_diff(lines1, lines2, lineterm="", n=2))
    added = [l for l in diff if l.startswith("+") and not l.startswith("+++")]
    removed = [l for l in diff if l.startswith("-") and not l.startswith("---")]
    return diff, added, removed


def ai_compare_documents(text1: str, text2: str, name1: str, name2: str) -> str:
    prompt = f"""Compare these two documents and provide a structured analysis:

1. **Key Differences**: What are the main content differences?
2. **Similarities**: What do they have in common?
3. **Document 1 Unique Content**: What is only in {name1}?
4. **Document 2 Unique Content**: What is only in {name2}?
5. **Recommendation**: Which document is more complete/recent? Why?

Document 1 ({name1}):
{text1[:4000]}

Document 2 ({name2}):
{text2[:4000]}"""

    response = client.chat.completions.create(
        model=MODEL,
        messages=[{"role": "user", "content": prompt}],
        max_tokens=1200,
        temperature=0.3,
    )
    return response.choices[0].message.content.strip()


def render_comparison_section(user_id):
    st.markdown("## ⚖️ Smart PDF Comparison")

    col1, col2 = st.columns(2)
    with col1:
        st.markdown("### 📄 Document 1")
        file1 = st.file_uploader("Upload first PDF", type=["pdf"], key="cmp_file1")
    with col2:
        st.markdown("### 📄 Document 2")
        file2 = st.file_uploader("Upload second PDF", type=["pdf"], key="cmp_file2")

    if not file1 or not file2:
        st.info("Upload two PDF documents to compare them.")
        return

    path1 = os.path.join(UPLOAD_DIR, f"cmp1_{user_id}_{file1.name}")
    path2 = os.path.join(UPLOAD_DIR, f"cmp2_{user_id}_{file2.name}")

    file1_key = f"cmp_saved_1_{user_id}_{file1.name}_{file1.size}"
    file2_key = f"cmp_saved_2_{user_id}_{file2.name}_{file2.size}"
    if st.session_state.get("_cmp_key1") != file1_key:
        with open(path1, "wb") as f:
            f.write(file1.getbuffer())
        st.session_state["_cmp_key1"] = file1_key
        st.session_state["_cmp_path1"] = path1
    if st.session_state.get("_cmp_key2") != file2_key:
        with open(path2, "wb") as f:
            f.write(file2.getbuffer())
        st.session_state["_cmp_key2"] = file2_key
        st.session_state["_cmp_path2"] = path2

    path1 = st.session_state.get("_cmp_path1", path1)
    path2 = st.session_state.get("_cmp_path2", path2)

    try:
        doc1 = fitz.open(path1)
        doc2 = fitz.open(path2)
        pages1, pages2 = doc1.page_count, doc2.page_count
        doc1.close()
        doc2.close()
    except Exception as e:
        st.error(f"Could not open PDF: {e}")
        return

    col1, col2, col3 = st.columns(3)
    with col1:
        st.metric("Doc 1 Pages", pages1)
    with col2:
        st.metric("Doc 2 Pages", pages2)
    with col3:
        st.metric("Page Difference", abs(pages1 - pages2))

    compare_mode = st.multiselect(
        "Comparison Methods",
        ["Text Similarity", "Diff View", "AI Analysis", "Side-by-Side Preview"],
        default=["Text Similarity", "Diff View"]
    )

    if st.button("🔍 Compare Documents", type="primary", use_container_width=True):
        text1 = extract_text(path1)
        text2 = extract_text(path2)

        if "Text Similarity" in compare_mode:
            sim = compute_similarity(text1, text2)
            st.markdown("### 📊 Similarity Score")
            st.metric("Similarity", f"{sim:.1%}")
            if sim >= 0.9:
                st.success("Documents are very similar (>90%)")
            elif sim >= 0.6:
                st.warning(f"Documents are moderately similar ({sim:.0%})")
            else:
                st.error(f"Documents are significantly different ({sim:.0%})")

        if "Diff View" in compare_mode:
            diff, added, removed = get_text_diff(text1, text2)
            st.markdown("### 📝 Text Differences")
            col_a, col_b, col_c = st.columns(3)
            col_a.metric("Lines Added", len(added))
            col_b.metric("Lines Removed", len(removed))
            col_c.metric("Net Change", len(added) - len(removed))

            with st.expander("📋 Detailed Diff (first 200 lines)", expanded=False):
                diff_text = "\n".join(diff[:200])
                if diff_text.strip():
                    st.code(diff_text, language="diff")
                else:
                    st.success("No text differences found!")

            if added:
                with st.expander(f"✅ Added Content ({len(added)} lines)"):
                    st.code("\n".join(added[:50]), language="text")
            if removed:
                with st.expander(f"❌ Removed Content ({len(removed)} lines)"):
                    st.code("\n".join(removed[:50]), language="text")

        if "AI Analysis" in compare_mode:
            with st.spinner("AI is analyzing the differences..."):
                ai_result = ai_compare_documents(text1, text2, file1.name, file2.name)
            st.markdown("### 🤖 AI Analysis")
            st.markdown(ai_result)

        if "Side-by-Side Preview" in compare_mode:
            st.markdown("### 🖼 Side-by-Side Preview (Page 1)")
            col_a, col_b = st.columns(2)
            with col_a:
                st.caption(f"**{file1.name}**")
                doc1 = fitz.open(path1)
                pix1 = doc1[0].get_pixmap(matrix=fitz.Matrix(1.2, 1.2))
                img1 = Image.open(io.BytesIO(pix1.tobytes("png")))
                doc1.close()
                st.image(img1, use_container_width=True)
            with col_b:
                st.caption(f"**{file2.name}**")
                doc2 = fitz.open(path2)
                pix2 = doc2[0].get_pixmap(matrix=fitz.Matrix(1.2, 1.2))
                img2 = Image.open(io.BytesIO(pix2.tobytes("png")))
                doc2.close()
                st.image(img2, use_container_width=True)
