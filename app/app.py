"""MyHR Assistant chat interface (Streamlit).

Run from the project root:
    streamlit run app/app.py
"""

import sys
import time
from pathlib import Path

import streamlit as st

# Let "from src..." work when Streamlit runs this file directly.
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from src.chatbot import get_answer, get_client  # noqa: E402
from src.prompts import DISCLAIMER  # noqa: E402

# Topic cards on the welcome screen: (icon, label, question asked on click).
TOPICS = [
    ("⏰", "Waktu kerja", "Berapa jam maksimum saya boleh bekerja seminggu?"),
    ("🏖️", "Cuti tahunan", "Saya dah kerja 3 tahun, berapa hari annual leave saya?"),
    ("💰", "Gaji & OT", "Berapa kadar bayaran OT pada hari biasa?"),
    ("👶", "Bersalin", "How long is maternity leave in Malaysia?"),
    ("📅", "Bayaran gaji", "Gaji bulan ni lambat, sepatutnya dibayar paling lewat bila?"),
    ("📄", "Notis berhenti", "Saya nak resign, kerja dah 6 tahun. Kena bagi notis berapa lama?"),
]

# Badge text and colours for each answer mode.
MODE_BADGE = {
    "llm": ("✨ Gemini + dataset", "#0F766E", "#CCFBF1"),
    "dataset": ("📚 Terus daripada dataset", "#1D4ED8", "#DBEAFE"),
    "out_of_scope": ("🚫 Di luar skop", "#B91C1C", "#FEE2E2"),
    "legal_referral": ("⚖️ Rujuk peguam / JTK", "#B45309", "#FEF3C7"),
    "small_talk": ("💬 Perbualan", "#6D28D9", "#EDE9FE"),
}

CSS = """
<style>
.block-container {padding-top: 3.5rem; max-width: 820px;}

/* Header banner */
.hero {
    background: linear-gradient(135deg, #1E3A8A 0%, #0F766E 100%);
    color: #FFFFFF; border-radius: 18px; padding: 26px 28px 22px;
    margin-bottom: 14px; box-shadow: 0 6px 20px rgba(15, 118, 110, 0.18);
}
.hero h1 {color: #FFFFFF; font-size: 1.9rem; margin: 0 0 4px 0; padding: 0;}
.hero p {color: #E0F2FE; margin: 0 0 12px 0; font-size: 0.98rem;}
.hero .chip {
    display: inline-block; background: rgba(255, 255, 255, 0.16);
    border: 1px solid rgba(255, 255, 255, 0.28); color: #FFFFFF;
    border-radius: 999px; padding: 3px 11px; margin: 0 6px 4px 0; font-size: 0.8rem;
}

/* Disclaimer strip */
.disclaimer {
    background: #FFFBEB; border: 1px solid #FCD34D; color: #78350F;
    border-radius: 12px; padding: 10px 14px; font-size: 0.88rem; margin-bottom: 18px;
}

/* Chat bubbles */
[data-testid="stChatMessage"] {
    border-radius: 16px; padding: 14px 16px; margin-bottom: 10px;
    background: #FFFFFF; border: 1px solid #E2E8F0;
    box-shadow: 0 1px 3px rgba(15, 23, 42, 0.05);
}
[data-testid="stChatMessage"]:has([data-testid="stChatMessageAvatarUser"]) {
    background: #EFF6FF; border-color: #BFDBFE;
}

/* Badges under each answer */
.badges {margin-top: 8px;}
.badge {
    display: inline-block; border-radius: 999px; padding: 2px 10px;
    margin: 0 6px 4px 0; font-size: 0.76rem; font-weight: 600;
}
.badge.grey {background: #F1F5F9; color: #475569; font-weight: 500;}
.note {color: #64748B; font-size: 0.78rem; margin-top: 2px;}

/* Welcome topic buttons */
div[data-testid="stButton"] button {border-radius: 12px; min-height: 3.2rem;}
.welcome {color: #334155; margin: 4px 0 10px 0;}
</style>
"""

st.set_page_config(page_title="MyHR Assistant", page_icon="⚖️", layout="centered")
st.markdown(CSS, unsafe_allow_html=True)

if "messages" not in st.session_state:
    st.session_state.messages = []
if "pending" not in st.session_state:
    st.session_state.pending = None  # topic question clicked on the welcome screen

# ---------- Sidebar ----------
with st.sidebar:
    st.markdown("## ⚖️ MyHR Assistant")
    st.caption("Akta Kerja 1955 · Employment Act 1955")

    if get_client() is None:
        st.warning(
            "Tiada GEMINI_API_KEY. Jawapan diambil terus daripada dataset.\n\n"
            "No API key: answers come straight from the dataset."
        )

    st.markdown("**Topik / Topics**")
    st.markdown(
        "- Waktu kerja & hari rehat\n"
        "- Gaji, OT & cuti umum\n"
        "- Cuti tahunan, sakit & bersalin\n"
        "- Notis & penamatan kerja\n"
        "- Hak pekerja & aduan"
    )

    # Filled in at the end of the script, after the new question is added.
    counter = st.empty()

    if st.button("🗑️ Padam perbualan / Clear chat", use_container_width=True):
        st.session_state.messages = []
        st.rerun()

    st.divider()
    st.markdown("**Perlukan bantuan lanjut?**")
    st.markdown(
        "- [Jabatan Tenaga Kerja (JTKSM)](https://jtksm.mohr.gov.my)\n"
        "- [Biro Bantuan Guaman](https://www.jbg.gov.my)"
    )
    st.caption(
        "Hanya untuk Semenanjung Malaysia dan Labuan. Sabah dan Sarawak "
        "mempunyai Ordinan Buruh sendiri."
    )

# ---------- Header ----------
st.markdown(
    """
    <div class="hero">
      <h1>⚖️ MyHR Assistant &amp; Legal Hub</h1>
      <p>Tanya apa sahaja tentang hak anda sebagai pekerja di Malaysia.<br>
         Ask anything about your rights as an employee in Malaysia.</p>
      <span class="chip">📘 Akta Kerja 1955</span>
      <span class="chip">🆕 Pindaan 2022</span>
      <span class="chip">🇲🇾 BM / English</span>
    </div>
    <div class="disclaimer">
      <b>Penafian / Disclaimer:</b> Maklumat am sahaja, <b>bukan nasihat
      undang-undang</b>. Untuk kes anda, hubungi Jabatan Tenaga Kerja (JTK) atau peguam.
    </div>
    """,
    unsafe_allow_html=True,
)


def badges_html(msg):
    label, fg, bg = MODE_BADGE[msg["mode"]]
    parts = [f'<span class="badge" style="color:{fg};background:{bg}">{label}</span>']
    if msg["sources"] and msg["mode"] in ("llm", "dataset"):
        ref = msg["sources"][0]["reference"]
        parts.append(f'<span class="badge grey">📖 {ref}</span>')
    if msg.get("sentiment") == "negative":
        parts.append('<span class="badge grey">💛 Empati</span>')
    elif msg.get("sentiment") == "confused":
        parts.append('<span class="badge grey">💡 Penerangan ringkas</span>')
    if msg.get("seconds") is not None:
        parts.append(f'<span class="badge grey">⏱️ {msg["seconds"]:.1f} s</span>')
    return (
        f'<div class="badges">{"".join(parts)}</div>'
        f'<div class="note">{DISCLAIMER[msg["language"]]}</div>'
    )


def show_bot_message(msg, index):
    st.markdown(msg["text"])
    st.markdown(badges_html(msg), unsafe_allow_html=True)
    if msg["sources"] and msg["mode"] in ("llm", "dataset"):
        with st.expander("🔎 Sumber daripada dataset / Sources"):
            for s in msg["sources"]:
                st.markdown(
                    f"**{s['question']}**  \n"
                    f"{s['category']} · {s['reference']} · "
                    f"skor persamaan {s['score']:.2f}"
                )
                st.progress(min(max(s["score"], 0.0), 1.0))
    st.feedback("thumbs", key=f"feedback_{index}")


# ---------- Chat history ----------
for i, msg in enumerate(st.session_state.messages):
    with st.chat_message(msg["role"]):
        if msg["role"] == "user":
            st.markdown(msg["text"])
        else:
            show_bot_message(msg, i)

# ---------- Welcome screen ----------
def ask_topic(example):
    st.session_state.pending = example


if not st.session_state.messages and not st.session_state.pending:
    with st.chat_message("assistant"):
        st.markdown(
            "**Hai! 👋 Saya MyHR Assistant.** Saya boleh terangkan hak anda di bawah "
            "Akta Kerja 1955, seperti waktu kerja, cuti, gaji dan penamatan kerja. "
            "Setiap jawapan disertakan seksyen Akta yang berkaitan.\n\n"
            "*Hi! I can explain your rights under the Employment Act 1955. "
            "You can ask in English too.*"
        )
    st.markdown(
        '<div class="welcome"><b>Pilih topik untuk bermula / Pick a topic to start:</b></div>',
        unsafe_allow_html=True,
    )
    cols = st.columns(3)
    for i, (icon, label, example) in enumerate(TOPICS):
        cols[i % 3].button(f"{icon} **{label}**", key=f"topic_{i}", help=example,
                           use_container_width=True, on_click=ask_topic, args=(example,))

question = st.chat_input("Taip soalan anda... / Type your question...")
if st.session_state.pending:
    question, st.session_state.pending = st.session_state.pending, None

if question:
    st.session_state.messages.append({"role": "user", "text": question})
    with st.chat_message("user"):
        st.markdown(question)

    with st.chat_message("assistant"):
        with st.spinner("Mencari jawapan dalam Akta Kerja... / Searching the Act..."):
            start = time.perf_counter()
            # Earlier messages (not the one just added), so the bot can
            # understand follow-ups such as "Kalau 3 tahun pula?".
            answer = get_answer(question, history=st.session_state.messages[:-1])
            seconds = time.perf_counter() - start
        msg = {
            "role": "assistant",
            "text": answer.text,
            "mode": answer.mode,
            "language": answer.language,
            "sentiment": answer.sentiment,
            "seconds": seconds,
            "sources": [
                {
                    "question": s.question,
                    "category": s.category,
                    "reference": s.reference,
                    "score": s.score,
                }
                for s in answer.sources
            ],
        }
        show_bot_message(msg, len(st.session_state.messages))
    st.session_state.messages.append(msg)

asked = sum(m["role"] == "user" for m in st.session_state.messages)
counter.metric("Soalan sesi ini / Questions asked", asked)
