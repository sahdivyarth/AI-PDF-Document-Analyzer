import os
import json
import streamlit as st
from openai import OpenAI

client = OpenAI(api_key=os.environ.get("OPENAI_API_KEY"))
MODEL = "gpt-4o-mini"


def truncate_text(text: str, max_chars: int = 12000) -> str:
    return text[:max_chars] + "\n\n[... text truncated ...]" if len(text) > max_chars else text


def classify_document(text: str) -> dict:
    prompt = f"""Analyze this document text and classify it. Return a JSON object with these exact keys:
- "type": one of [Invoice, Resume, Research Paper, Book, Legal Document, Medical Report, Government Form, Email, Report, Other]
- "confidence": float 0-1
- "language": detected primary language
- "summary_one_line": one sentence summary
- "keywords": list of 5 key terms

Document text (first 3000 chars):
{truncate_text(text, 3000)}

Return ONLY valid JSON, no markdown fences."""

    response = client.chat.completions.create(
        model=MODEL,
        messages=[{"role": "user", "content": prompt}],
        max_tokens=500,
        temperature=0.2,
    )
    raw = response.choices[0].message.content.strip()
    try:
        raw = raw.replace("```json", "").replace("```", "").strip()
        return json.loads(raw)
    except Exception:
        return {"type": "Unknown", "confidence": 0.0, "language": "English",
                "summary_one_line": raw[:200], "keywords": []}


def generate_summary(text: str, mode: str = "executive") -> str:
    prompts = {
        "executive": "Write a concise executive summary (3-5 paragraphs) of the document below.",
        "key_points": "List the 8-10 most important key points from the document below as bullet points.",
        "dates": "Extract ALL dates, deadlines, timelines, and time references from the document below. Format as a numbered list with context.",
        "names": "Extract ALL person names, organization names, and proper nouns from the document. Format as a categorized list.",
        "action_items": "Extract ALL action items, tasks, obligations, and next steps from the document. Format as a numbered checklist.",
    }
    instruction = prompts.get(mode, prompts["executive"])
    prompt = f"{instruction}\n\nDocument:\n{truncate_text(text, 10000)}"
    response = client.chat.completions.create(
        model=MODEL,
        messages=[{"role": "user", "content": prompt}],
        max_tokens=1500,
        temperature=0.3,
    )
    return response.choices[0].message.content.strip()


def answer_question(text: str, question: str, chat_history: list) -> str:
    system_msg = (
        "You are an expert document analyst. Answer questions about the document accurately. "
        "Always cite the relevant section or page context when possible. "
        "If the answer is not in the document, say so clearly."
    )
    messages = [{"role": "system", "content": system_msg}]
    context_msg = f"DOCUMENT CONTENT:\n{truncate_text(text, 10000)}\n\n---\nAnswer questions about this document."
    messages.append({"role": "user", "content": context_msg})
    messages.append({"role": "assistant", "content": "I have read the document and am ready to answer your questions."})

    for turn in chat_history[-6:]:
        messages.append({"role": "user", "content": turn["question"]})
        messages.append({"role": "assistant", "content": turn["answer"]})

    messages.append({"role": "user", "content": question})

    response = client.chat.completions.create(
        model=MODEL,
        messages=messages,
        max_tokens=1000,
        temperature=0.3,
    )
    return response.choices[0].message.content.strip()


def render_document_analysis():
    st.markdown("## 🧠 Document Analysis & Classification")
    if "current_text" not in st.session_state or not st.session_state.current_text:
        st.info("📂 Please upload a PDF document first.")
        return

    text = st.session_state.current_text
    if len(text.strip()) < 50:
        st.warning("The extracted text is too short. Try OCR for scanned documents.")
        return

    if st.button("🔍 Analyze Document", type="primary", use_container_width=True):
        with st.spinner("Analyzing document with AI..."):
            result = classify_document(text)
            st.session_state.doc_classification = result

    if "doc_classification" in st.session_state:
        r = st.session_state.doc_classification
        col1, col2, col3 = st.columns(3)
        with col1:
            st.metric("Document Type", r.get("type", "Unknown"))
        with col2:
            confidence = r.get("confidence", 0)
            st.metric("Confidence", f"{confidence:.0%}")
        with col3:
            st.metric("Language", r.get("language", "Unknown"))

        if r.get("summary_one_line"):
            st.info(f"**Summary:** {r['summary_one_line']}")

        if r.get("keywords"):
            st.markdown("**Keywords:**")
            cols = st.columns(len(r["keywords"]))
            for i, kw in enumerate(r["keywords"]):
                cols[i].success(kw)

        meta = {
            "Total Characters": len(text),
            "Word Count": len(text.split()),
            "Line Count": len(text.splitlines()),
            "Page Count": st.session_state.get("current_page_count", "N/A"),
        }
        with st.expander("📊 Document Statistics"):
            for k, v in meta.items():
                st.text(f"{k}: {v}")


def render_ai_summary():
    st.markdown("## 📋 AI Document Summary")
    if "current_text" not in st.session_state or not st.session_state.current_text:
        st.info("📂 Please upload a PDF document first.")
        return

    text = st.session_state.current_text
    if len(text.strip()) < 50:
        st.warning("Insufficient text. Try OCR for scanned documents.")
        return

    modes = {
        "📝 Executive Summary": "executive",
        "🔑 Key Points": "key_points",
        "📅 Important Dates": "dates",
        "👤 Important Names": "names",
        "✅ Action Items": "action_items",
    }

    cols = st.columns(len(modes))
    for i, (label, mode) in enumerate(modes.items()):
        if cols[i].button(label, use_container_width=True):
            with st.spinner(f"Generating {label}..."):
                result = generate_summary(text, mode)
                st.session_state[f"summary_{mode}"] = result
                st.session_state.last_summary_mode = mode

    if "last_summary_mode" in st.session_state:
        mode = st.session_state.last_summary_mode
        result = st.session_state.get(f"summary_{mode}", "")
        if result:
            st.markdown("---")
            st.markdown(f"### Result")
            st.markdown(result)
            st.download_button(
                "⬇️ Download Summary",
                data=result,
                file_name=f"summary_{mode}.txt",
                mime="text/plain",
                use_container_width=True
            )


def render_qa_chat():
    st.markdown("## 💬 Chat with Document")
    if "current_text" not in st.session_state or not st.session_state.current_text:
        st.info("📂 Please upload a PDF document first.")
        return

    text = st.session_state.current_text
    if len(text.strip()) < 50:
        st.warning("Insufficient text. Try OCR for scanned documents.")
        return

    if "chat_history" not in st.session_state:
        st.session_state.chat_history = []

    st.info(f"💡 Chatting with: **{st.session_state.get('current_filename', 'document')}** "
            f"({len(text)} characters)")

    for turn in st.session_state.chat_history:
        with st.chat_message("user"):
            st.write(turn["question"])
        with st.chat_message("assistant"):
            st.write(turn["answer"])

    question = st.chat_input("Ask a question about the document...")
    if question:
        with st.chat_message("user"):
            st.write(question)
        with st.chat_message("assistant"):
            with st.spinner("Thinking..."):
                answer = answer_question(text, question, st.session_state.chat_history)
            st.write(answer)
        st.session_state.chat_history.append({"question": question, "answer": answer})

    if st.session_state.chat_history:
        col1, col2 = st.columns([3, 1])
        with col2:
            if st.button("🗑 Clear Chat", use_container_width=True):
                st.session_state.chat_history = []
                st.rerun()
        with col1:
            chat_export = "\n\n".join(
                [f"Q: {t['question']}\nA: {t['answer']}" for t in st.session_state.chat_history]
            )
            st.download_button(
                "⬇️ Export Chat",
                data=chat_export,
                file_name="chat_history.txt",
                mime="text/plain",
                use_container_width=True
            )
