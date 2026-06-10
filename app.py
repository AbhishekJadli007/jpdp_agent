# app.py  —  JPDP Data Breach Assistant
# Features: text chat, voice input, file/PDF/image upload, smart triage
# Run with:   streamlit run app.py

import re, io, os
import streamlit as st
from streamlit_mic_recorder import mic_recorder
from openai import OpenAI
from dotenv import load_dotenv

load_dotenv()

from agents import ask_next_question, extract_text_from_file
from manager import handle_case
from form_schema import FORM_FIELDS

# ── Groq client for Whisper transcription ───────────────────────────────────
groq_client = OpenAI(
    api_key=os.getenv("GROQ_API_KEY"),
    base_url="https://api.groq.com/openai/v1",
)

def transcribe_audio(audio_bytes):
    audio_file = io.BytesIO(audio_bytes)
    audio_file.name = "recording.wav"
    result = groq_client.audio.transcriptions.create(
        model="whisper-large-v3-turbo",
        file=audio_file,
        language="en",
    )
    return result.text.strip()

# ── Page config ──────────────────────────────────────────────────────────────
st.set_page_config(page_title="JPDP Data Breach Assistant", layout="wide")
st.title("🛡️ JPDP Data Breach Assistant")

# ── Section groupings ────────────────────────────────────────────────────────
SECTIONS = {
    "Data Controller Details": [
        "organization","controller_address","contact_person",
        "reporting_party","report_date",
    ],
    "Section A — Basic Information": [
        "notification_type","within_72_hours",
    ],
    "Section B — Details of the Personal Data Breach": [
        "when_aware","how_detected","how_compromised","root_cause",
        "root_cause_identified","affected_systems","data_location",
        "incident_status","other_parties_affected",
    ],
    "Section C — Details of Compromised Data": [
        "data_types_affected","number_of_data_subjects","only_malaysian",
    ],
    "Section D — Containment and Recovery Actions": [
        "harm_risks","containment_actions","data_subject_actions",
    ],
    "Section E — Communication and Notice": [
        "contacted_threat_actor","authorities_notified",
        "data_subjects_notified","notification_method",
    ],
    "Section F — Other": ["additional_info"],
}

FIELD_LABEL = {f["key"]: f["label"] for f in FORM_FIELDS}

# ── Render form as clean table (exactly like the screenshot) ─────────────────
def render_form(form):
    for section_title, keys in SECTIONS.items():
        st.markdown(f"### {section_title}")

        # Build rows for this section
        rows = []
        for key in keys:
            raw = form.get(key, "Not provided")
            if isinstance(raw, dict):
                display = "; ".join(f"{k}: {v}" for k, v in raw.items())
            elif isinstance(raw, list):
                display = ", ".join(str(v) for v in raw)
            else:
                display = str(raw)
            rows.append((FIELD_LABEL.get(key, key), display))

        # Render as HTML table — matches the screenshot style exactly
        table_html = """
        <style>
        .jpdp-table {
            width: 100%;
            border-collapse: collapse;
            margin-bottom: 8px;
            font-size: 15px;
        }
        .jpdp-table td {
            border: 1px solid #3a3a3a;
            padding: 10px 14px;
            vertical-align: top;
        }
        .jpdp-table tr:nth-child(odd) td {
            background-color: #1e1e1e;
        }
        .jpdp-table tr:nth-child(even) td {
            background-color: #161616;
        }
        .jpdp-table td:first-child {
            font-weight: bold;
            width: 38%;
            color: #e0e0e0;
        }
        .jpdp-table td:last-child {
            color: #ffffff;
        }
        </style>
        <table class="jpdp-table">
        """
        for label, value in rows:
            table_html += f"<tr><td>{label}</td><td>{value}</td></tr>"
        table_html += "</table>"
        st.markdown(table_html, unsafe_allow_html=True)
        st.markdown("")  # small spacer between sections


def render_classification(text):
    st.markdown("### ⚖️ Suggested PDPA Classification")
    st.caption("Preliminary suggestion for officer review — not a final legal decision.")
    st.markdown(text)
    st.info("📌 This is a suggestion for a JPDP officer — not a final legal determination.")


# ── Session state ────────────────────────────────────────────────────────────
if "messages" not in st.session_state:
    st.session_state.messages = [{
        "role": "assistant",
        "content": (
            "Hello! I can help you report a personal data problem to JPDP. "
            "Please tell me what happened in your own words. You can also "
            "**upload a document or screenshot** as evidence, or use the "
            "🎙️ microphone to speak."
        ),
    }]
if "report"        not in st.session_state: st.session_state.report = None
if "last_audio_id" not in st.session_state: st.session_state.last_audio_id = None

# ── Show conversation ────────────────────────────────────────────────────────
for msg in st.session_state.messages:
    with st.chat_message(msg["role"]):
        st.markdown(msg["content"])

# ── Input row: text | mic | file upload ─────────────────────────────────────
st.markdown("---")
col_text, col_mic, col_file = st.columns([4, 1, 1])

with col_mic:
    st.markdown("🎙️ **Voice**")
    audio = mic_recorder(
        start_prompt="⏺ Record",
        stop_prompt="⏹ Stop",
        just_once=True,
        use_container_width=True,
        key="mic",
    )

with col_file:
    st.markdown("📎 **Upload**")
    uploaded_file = st.file_uploader(
        "PDF / Image",
        type=["pdf","png","jpg","jpeg","webp"],
        label_visibility="collapsed",
        key="uploader",
    )

with col_text:
    user_text = st.chat_input("Type your message, upload a file, or use the mic 🎙️")

# ── Handle voice → text ──────────────────────────────────────────────────────
if audio and audio.get("id") != st.session_state.last_audio_id:
    st.session_state.last_audio_id = audio["id"]
    with st.spinner("🎙️ Transcribing your voice..."):
        try:
            user_text = transcribe_audio(audio["bytes"])
            st.success(f"🎙️ Transcribed: *{user_text}*")
        except Exception as e:
            st.error(f"Transcription failed: {e}")
            user_text = None

# ── Handle file upload ───────────────────────────────────────────────────────
process_message = False
if uploaded_file is not None:
    file_bytes = uploaded_file.read()
    mime_type  = uploaded_file.type
    with st.spinner(f"📄 Reading {uploaded_file.name}..."):
        try:
            extracted = extract_text_from_file(file_bytes, mime_type)
            file_message = (
                f"[Uploaded file: {uploaded_file.name}]\n\n"
                f"Extracted content:\n{extracted}"
            )
            with st.chat_message("user"):
                st.markdown(f"📎 *Uploaded: {uploaded_file.name}*")
                with st.expander("View extracted content"):
                    st.markdown(extracted[:1500] + ("..." if len(extracted) > 1500 else ""))
            st.session_state.messages.append({"role": "user", "content": file_message})
            user_text = None
            process_message = True
        except Exception as e:
            st.error(f"Could not read file: {e}")

# ── Handle text / voice message ──────────────────────────────────────────────
if user_text:
    st.session_state.messages.append({"role": "user", "content": user_text})
    with st.chat_message("user"):
        st.markdown(user_text)
    process_message = True

# ── Get assistant reply ──────────────────────────────────────────────────────
if process_message:
    with st.chat_message("assistant"):
        with st.spinner("Thinking..."):
            try:
                reply = ask_next_question(st.session_state.messages)
            except Exception as e:
                st.error(f"⚠️ API Error: {e}")
                st.stop()

        if reply.startswith("NOT_PDPA::"):
            # Complaint rejected at pre-triage — no follow-up questions wasted.
            explanation = reply[len("NOT_PDPA::"):]
            st.session_state.report = {
                "is_complaint": False,
                "reason": "Pre-triage rejection (keyword match).",
                "explanation": explanation,
                "form": None,
                "classification": None,
            }
            reject_msg = "⚠️ This complaint may not fall under the PDPA. Please see the details below."
            st.markdown(reject_msg)
            st.session_state.messages.append({"role": "assistant", "content": reject_msg})

        elif "READY_TO_FILE" in reply:
            transcript = "\n".join(
                f"{m['role']}: {m['content']}" for m in st.session_state.messages
            )
            with st.spinner("Filling the form and checking the law..."):
                try:
                    st.session_state.report = handle_case(transcript)
                except Exception as e:
                    st.error(f"⚠️ Error generating report: {e}")
                    st.stop()
            done_msg = "✅ Thank you. I have enough to prepare the report below."
            st.markdown(done_msg)
            st.session_state.messages.append({"role": "assistant", "content": done_msg})

        else:
            st.markdown(reply)
            st.session_state.messages.append({"role": "assistant", "content": reply})

# ── Show finished report ─────────────────────────────────────────────────────
if st.session_state.report is not None:
    result = st.session_state.report
    st.markdown("---")

    if not result["is_complaint"]:
        st.warning("⚠️ This complaint may not fall under the PDPA.")
        st.markdown("### 📋 What this means for you")
        explanation = result.get("explanation") or result.get("reason", "")
        st.info(explanation)
        st.markdown("""
---
**Common reasons a complaint may not be covered by the PDPA:**

| Situation | Why not covered | What to do instead |
|---|---|---|
| Government agency (LHDN, JPJ, PDRM etc.) | Exempt under PDPA Section 3(1) | Complain to the Ministry or MACC |
| Police / court / MyKad records | Public authority official function | File with relevant ministry or ombudsman |
| Personal/domestic sharing | PDPA Section 45 — only covers commercial use | PDRM or MCMC for harassment |
| Bank / credit bureau | Regulated separately by Bank Negara | BNMLINK: 1-300-88-5465 |
| Workplace harassment / verbal abuse | Not a data issue — PDPA only covers data processing | Jabatan Tenaga Kerja or Industrial Court |

> 💡 If you believe this assessment is wrong, contact JPDP directly:
> **dbnpdp@pdp.gov.my** | **03-8911 5000**
""")
    else:
        tab1, tab2 = st.tabs(["📄 Data Breach Form", "⚖️ PDPA Classification"])
        with tab1:
            render_form(result["form"])
        with tab2:
            render_classification(result["classification"])