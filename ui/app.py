# ui/app.py
import streamlit as st
import os
import requests

API_URL = os.getenv("API_URL", "http://localhost:8000")

st.set_page_config(page_title="Indian Law Query Assistant", layout="wide")
st.title("Indian Law Query Assistant — Offline (Demo)")

conv_id = st.text_input("Conversation ID (optional)")
query = st.text_area("Enter your legal question", height=180)
top_k = st.number_input("Top K", min_value=1, max_value=20, value=6)

col1, col2, col3 = st.columns([1,1,1])

with col1:
    if st.button("Ask"):
        if not query.strip():
            st.warning("Please enter a question")
        else:
            with st.spinner("Fetching..."):
                payload = {"query": query, "conversation_id": conv_id or None, "top_k": top_k}
                try:
                    resp = requests.post(f"{API_URL}/query", json=payload, timeout=120)
                    resp.raise_for_status()
                except Exception as e:
                    st.error(f"Request failed: {e}")
                else:
                    data = resp.json()
                    st.subheader("Answer")
                    st.write(data.get("answer"))
                    st.subheader("Sources")
                    for s in data.get("sources", []):
                        st.write(f"- {s.get('source')} (chunk {s.get('chunk')})")
                    st.write("Conversation ID:", data.get("conversation_id"))

with col2:
    if st.button("Cross-reference"):
        if not query.strip():
            st.warning("Please enter a question")
        else:
            with st.spinner("Cross-referencing..."):
                payload = {"query": query, "conversation_id": conv_id or None, "top_k": top_k}
                try:
                    resp = requests.post(f"{API_URL}/cross-reference", json=payload, timeout=120)
                    resp.raise_for_status()
                except Exception as e:
                    st.error(f"Request failed: {e}")
                else:
                    st.subheader("Cross-reference Analysis")
                    st.write(resp.json().get("analysis"))

with col3:
    if st.button("Summarize Judgment (paste text in query box)"):
        if not query.strip():
            st.warning("Paste judgement text into the query box")
        else:
            with st.spinner("Summarizing..."):
                try:
                    resp = requests.post(f"{API_URL}/summarize-judgment", json={"text": query}, timeout=120)
                    resp.raise_for_status()
                except Exception as e:
                    st.error(f"Request failed: {e}")
                else:
                    st.subheader("Judgment Summary")
                    st.write(resp.json().get("summary"))

