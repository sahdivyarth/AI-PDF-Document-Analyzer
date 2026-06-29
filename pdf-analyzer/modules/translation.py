import os
import streamlit as st
from openai import OpenAI

client = OpenAI(api_key=os.environ.get("OPENAI_API_KEY"))
MODEL = "gpt-4o-mini"

LANGUAGES = {
    "English": "English",
    "Hindi": "Hindi (हिंदी)",
    "French": "French (Français)",
    "German": "German (Deutsch)",
    "Spanish": "Spanish (Español)",
    "Arabic": "Arabic (العربية)",
    "Chinese (Simplified)": "Chinese Simplified (简体中文)",
    "Japanese": "Japanese (日本語)",
    "Portuguese": "Portuguese (Português)",
    "Russian": "Russian (Русский)",
    "Italian": "Italian (Italiano)",
    "Korean": "Korean (한국어)",
}


def translate_text(text: str, source_lang: str, target_lang: str) -> str:
    prompt = f"""Translate the following text from {source_lang} to {target_lang}.
Preserve the original formatting, paragraph breaks, bullet points, numbered lists, and structure.
Do not add any commentary or explanation — return only the translated text.

Text to translate:
{text}"""

    response = client.chat.completions.create(
        model=MODEL,
        messages=[{"role": "user", "content": prompt}],
        max_tokens=4000,
        temperature=0.2,
    )
    return response.choices[0].message.content.strip()


def render_translation_section():
    st.markdown("## 🌐 AI Translation")

    if "current_text" not in st.session_state or not st.session_state.current_text:
        st.info("📂 Please upload a PDF document first.")
        return

    full_text = st.session_state.current_text

    col1, col2, col3 = st.columns([2, 1, 2])
    with col1:
        source_lang = st.selectbox("Source Language", list(LANGUAGES.keys()), index=0)
    with col2:
        st.markdown("<br>", unsafe_allow_html=True)
        swap = st.button("⇄ Swap", use_container_width=True)
    with col3:
        lang_list = list(LANGUAGES.keys())
        hindi_index = lang_list.index("Hindi") if "Hindi" in lang_list else 1
        target_lang = st.selectbox("Target Language", lang_list, index=hindi_index)

    if swap:
        st.session_state._swap_src = target_lang
        st.session_state._swap_tgt = source_lang
        st.rerun()

    if hasattr(st.session_state, "_swap_src"):
        source_lang = st.session_state._swap_src
        target_lang = st.session_state._swap_tgt
        del st.session_state._swap_src
        del st.session_state._swap_tgt

    tab1, tab2 = st.tabs(["📄 Translate Document", "✏️ Translate Custom Text"])

    with tab1:
        preview_chars = 1500
        st.text_area(
            "Document text preview (first 1500 chars):",
            value=full_text[:preview_chars],
            height=150,
            disabled=True
        )

        max_chars = 8000
        translate_chars = min(len(full_text), max_chars)
        if len(full_text) > max_chars:
            st.warning(f"⚠️ Document is large. Translating first {max_chars:,} characters.")

        if st.button(f"🌐 Translate to {target_lang}", type="primary", use_container_width=True):
            with st.spinner(f"Translating to {LANGUAGES[target_lang]}..."):
                translated = translate_text(
                    full_text[:max_chars],
                    LANGUAGES[source_lang],
                    LANGUAGES[target_lang]
                )
                st.session_state.translated_text = translated
                st.session_state.translation_langs = (source_lang, target_lang)

        if "translated_text" in st.session_state and st.session_state.translated_text:
            st.markdown(f"### ✅ Translation ({source_lang} → {target_lang})")
            st.text_area("", value=st.session_state.translated_text, height=400, label_visibility="collapsed")
            col_a, col_b = st.columns(2)
            with col_a:
                st.download_button(
                    "⬇️ Download Translation (TXT)",
                    data=st.session_state.translated_text,
                    file_name=f"translation_{target_lang.lower()}.txt",
                    mime="text/plain",
                    use_container_width=True
                )
            with col_b:
                word_count = len(st.session_state.translated_text.split())
                st.metric("Words Translated", word_count)

    with tab2:
        custom_text = st.text_area(
            "Enter text to translate:",
            height=200,
            placeholder="Type or paste text here..."
        )
        if st.button("🌐 Translate Custom Text", type="primary", use_container_width=True):
            if custom_text.strip():
                with st.spinner("Translating..."):
                    result = translate_text(custom_text, LANGUAGES[source_lang], LANGUAGES[target_lang])
                st.markdown(f"### Result ({source_lang} → {target_lang})")
                st.text_area("", value=result, height=200, label_visibility="collapsed")
                st.download_button(
                    "⬇️ Download",
                    data=result,
                    file_name="translation.txt",
                    mime="text/plain"
                )
            else:
                st.warning("Please enter some text to translate.")
