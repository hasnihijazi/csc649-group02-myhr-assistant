"""MyHR Assistant chat interface (Streamlit).

Run from the project root:
    streamlit run app/app.py
"""

import sys
from pathlib import Path

import streamlit as st

# Let "from src..." work when Streamlit runs this file directly.
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from src.chatbot import MODEL_NAME, get_answer, get_client  # noqa: E402
from src.prompts import DISCLAIMER  # noqa: E402

EXAMPLES = [
    "Berapa jam maksimum saya boleh bekerja seminggu?",
    "Saya dah kerja 3 tahun, berapa hari annual leave saya?",
    "How long is maternity leave in Malaysia?",
    "Gaji bulan ni lambat, sepatutnya dibayar paling lewat bila?",
]

MODE_LABEL = {
    "llm": "Dijana oleh Gemini daripada dataset kami",
    "dataset": "Jawapan terus daripada dataset kami",
    "out_of_scope": "Di luar skop",
    "legal_referral": "Bukan nasihat undang-undang",
}

st.set_page_config(page_title="MyHR Assistant", page_icon="⚖️", layout="centered")

with st.sidebar:
    st.header("⚖️ MyHR Assistant")
    st.write(
        "Tanya tentang **Akta Kerja 1955** (pindaan 2022): waktu kerja, cuti, "
        "gaji, kerja lebih masa, bersalin dan penamatan kerja."
    )
    st.write("Ask in **Bahasa Melayu** or **English**.")
    if get_client() is None:
        st.warning(
            "Tiada GEMINI_API_KEY. Jawapan diambil terus daripada dataset.\n\n"
            "No API key found: answers come straight from the dataset."
        )
    else:
        st.success(f"Model: {MODEL_NAME}")
    st.caption(
        "Hanya untuk Semenanjung Malaysia dan Labuan. Sabah dan Sarawak "
        "mempunyai Ordinan Buruh sendiri."
    )
    if st.button("Padam perbualan / Clear chat"):
        st.session_state.messages = []
        st.rerun()

st.title("MyHR Assistant & Legal Hub")
st.info(
    "**Penafian / Disclaimer:** Chatbot ini memberi maklumat am sahaja, **bukan "
    "nasihat undang-undang**. Untuk kes anda, hubungi Jabatan Tenaga Kerja (JTK) "
    "atau peguam."
)

if "messages" not in st.session_state:
    st.session_state.messages = []


def show_bot_message(msg):
    st.markdown(msg["text"])
    st.caption(f"{MODE_LABEL[msg['mode']]} · {DISCLAIMER[msg['language']]}")
    if msg["sources"] and msg["mode"] in ("llm", "dataset"):
        with st.expander("Sumber daripada dataset / Sources"):
            for s in msg["sources"]:
                st.markdown(
                    f"**{s['question']}**  \n{s['reference']} · "
                    f"skor persamaan {s['score']:.2f}"
                )


for msg in st.session_state.messages:
    with st.chat_message(msg["role"]):
        if msg["role"] == "user":
            st.markdown(msg["text"])
        else:
            show_bot_message(msg)

# Example questions, shown until the user asks something.
clicked = None
if not st.session_state.messages:
    st.write("Cuba soalan ini / Try one of these:")
    cols = st.columns(2)
    for i, example in enumerate(EXAMPLES):
        if cols[i % 2].button(example, use_container_width=True):
            clicked = example

question = st.chat_input("Taip soalan anda... / Type your question...") or clicked

if question:
    st.session_state.messages.append({"role": "user", "text": question})
    with st.chat_message("user"):
        st.markdown(question)

    with st.chat_message("assistant"):
        with st.spinner("Mencari jawapan..."):
            answer = get_answer(question)
        msg = {
            "role": "assistant",
            "text": answer.text,
            "mode": answer.mode,
            "language": answer.language,
            "sources": [
                {"question": s.question, "reference": s.reference, "score": s.score}
                for s in answer.sources
            ],
        }
        show_bot_message(msg)
    st.session_state.messages.append(msg)
