import re
import json
import os
import streamlit as st
from openai import OpenAI

client = OpenAI(api_key=os.environ.get("OPENAI_API_KEY"))
MODEL = "gpt-4o-mini"


def extract_with_regex(text: str) -> dict:
    results = {}

    email_pattern = r'\b[A-Za-z0-9._%+\-]+@[A-Za-z0-9.\-]+\.[A-Za-z]{2,}\b'
    results["emails"] = list(set(re.findall(email_pattern, text)))

    phone_patterns = [
        r'\+?[\d\s\-\(\)]{10,15}',
        r'\b\d{3}[-.\s]?\d{3}[-.\s]?\d{4}\b',
        r'\(\d{3}\)\s*\d{3}[-.\s]?\d{4}',
        r'\+\d{1,3}[\s\-]?\d{1,4}[\s\-]?\d{4,10}',
    ]
    phones = set()
    for pat in phone_patterns:
        for m in re.finditer(pat, text):
            val = m.group().strip()
            digits = re.sub(r'\D', '', val)
            if 7 <= len(digits) <= 15:
                phones.add(val)
    results["phones"] = list(phones)

    date_patterns = [
        r'\b\d{1,2}[\/\-\.]\d{1,2}[\/\-\.]\d{2,4}\b',
        r'\b(?:January|February|March|April|May|June|July|August|September|October|November|December)\s+\d{1,2},?\s+\d{4}\b',
        r'\b(?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)\.?\s+\d{1,2},?\s+\d{4}\b',
        r'\b\d{4}[-\/]\d{2}[-\/]\d{2}\b',
    ]
    dates = set()
    for pat in date_patterns:
        dates.update(re.findall(pat, text, re.IGNORECASE))
    results["dates"] = list(dates)

    currency_pattern = r'(?:USD|EUR|GBP|INR|JPY|CNY|AUD|CAD|CHF|\$|€|£|₹|¥|₩)\s*[\d,]+(?:\.\d{1,2})?|[\d,]+(?:\.\d{1,2})?\s*(?:USD|EUR|GBP|INR|JPY|CNY|AUD|CAD)'
    results["currency"] = list(set(re.findall(currency_pattern, text)))

    url_pattern = r'https?://(?:[-\w.]|(?:%[\da-fA-F]{2}))+'
    results["urls"] = list(set(re.findall(url_pattern, text)))

    return results


def extract_with_ai(text: str) -> dict:
    prompt = f"""Extract structured information from the following document text.
Return a JSON object with these keys:
- "names": list of person names (full names only)
- "organizations": list of company/organization names
- "addresses": list of physical addresses
- "job_titles": list of job titles/positions mentioned
- "tables_summary": list of strings describing any tables found (e.g., "Price table with 3 rows")

Document text:
{text[:6000]}

Return ONLY valid JSON. No markdown fences."""

    response = client.chat.completions.create(
        model=MODEL,
        messages=[{"role": "user", "content": prompt}],
        max_tokens=1000,
        temperature=0.1,
    )
    raw = response.choices[0].message.content.strip()
    try:
        raw = raw.replace("```json", "").replace("```", "").strip()
        return json.loads(raw)
    except Exception:
        return {"names": [], "organizations": [], "addresses": [], "job_titles": [], "tables_summary": []}


def extract_tables_from_text(text: str) -> str:
    prompt = f"""Identify and extract any tables from the following document text.
For each table found:
1. Give it a descriptive title
2. Represent it in a clean markdown table format

If no tables are found, respond with "No tables found in this document."

Document text:
{text[:6000]}"""

    response = client.chat.completions.create(
        model=MODEL,
        messages=[{"role": "user", "content": prompt}],
        max_tokens=1500,
        temperature=0.1,
    )
    return response.choices[0].message.content.strip()


def render_extraction_section():
    st.markdown("## 📊 Information Extraction")

    if "current_text" not in st.session_state or not st.session_state.current_text:
        st.info("📂 Please upload a PDF document first.")
        return

    text = st.session_state.current_text

    col1, col2 = st.columns(2)
    with col1:
        run_regex = st.checkbox("Regex Extraction (fast)", value=True,
                                help="Emails, phones, dates, currency, URLs")
    with col2:
        run_ai = st.checkbox("AI Extraction (accurate)", value=True,
                             help="Names, organizations, addresses")

    run_tables = st.checkbox("Extract Tables", value=False,
                             help="Identify and reconstruct tables from text")

    if st.button("🔎 Extract Information", type="primary", use_container_width=True):
        all_results = {}

        if run_regex:
            with st.spinner("Running regex extraction..."):
                regex_results = extract_with_regex(text)
                all_results.update(regex_results)

        if run_ai:
            with st.spinner("Running AI-powered extraction..."):
                ai_results = extract_with_ai(text)
                all_results.update(ai_results)

        if run_tables:
            with st.spinner("Extracting tables..."):
                table_text = extract_tables_from_text(text)
                st.session_state.extracted_tables = table_text

        st.session_state.extraction_results = all_results
        st.success("✅ Extraction complete!")

    if "extraction_results" in st.session_state and st.session_state.extraction_results:
        results = st.session_state.extraction_results

        display_map = {
            "names": ("👤 Names", "success"),
            "emails": ("📧 Emails", "info"),
            "phones": ("📞 Phone Numbers", "warning"),
            "organizations": ("🏢 Organizations", "success"),
            "addresses": ("📍 Addresses", "info"),
            "dates": ("📅 Dates", "warning"),
            "currency": ("💰 Currency", "success"),
            "urls": ("🔗 URLs", "info"),
            "job_titles": ("💼 Job Titles", "warning"),
        }

        st.markdown("### Extraction Results")
        for key, (label, badge_type) in display_map.items():
            items = results.get(key, [])
            if items:
                with st.expander(f"{label} ({len(items)} found)", expanded=True):
                    if key == "addresses":
                        for addr in items:
                            st.text(addr)
                    else:
                        cols = st.columns(min(len(items), 4))
                        for i, item in enumerate(items[:20]):
                            cols[i % 4].code(str(item)[:60])

        json_export = json.dumps(results, indent=2, ensure_ascii=False)
        st.download_button(
            "⬇️ Download as JSON",
            data=json_export,
            file_name="extracted_info.json",
            mime="application/json",
            use_container_width=True
        )

    if "extracted_tables" in st.session_state and st.session_state.extracted_tables:
        st.markdown("### 📋 Extracted Tables")
        st.markdown(st.session_state.extracted_tables)
