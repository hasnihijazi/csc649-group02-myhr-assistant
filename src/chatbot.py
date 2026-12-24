"""MyHR Assistant backend: get_answer() is the one function the app calls.

Pipeline:
1. Detect the language (Bahasa Melayu or English) and the mood of the message.
2. Thanks or a greeting gets a short friendly reply.
3. If the user asks for legal advice (sue, draft a summons...), refer them on.
4. A short follow-up ("Kalau 3 tahun pula?") is joined to the previous
   question, so the bot remembers the topic of the conversation.
5. Search the dataset for the most similar Q&A pairs.
6. If nothing is similar enough, say the question is outside our scope.
7. Otherwise put the pairs, the recent conversation and the question in a
   prompt and ask Gemini. Without an API key (or if the API fails), reply with
   the best dataset answer.
8. If the user sounds upset or confused, start the answer with a line of
   empathy or reassurance. Gemini is also asked to notice distress that the
   keyword check misses.
"""

from __future__ import annotations

import os
import re
from dataclasses import dataclass, field
from functools import lru_cache

from dotenv import load_dotenv

from src import prompts
from src.retriever import Match, Retriever

load_dotenv()

MODEL_NAME = os.getenv("GEMINI_MODEL", "gemini-3.5-flash-lite")
TEMPERATURE = 0.2
MAX_OUTPUT_TOKENS = 512
TOP_K = 3
# Give up on the API after this long and use the dataset answer instead,
# so the user never waits minutes when Gemini is busy.
API_TIMEOUT_MS = 20_000
API_ATTEMPTS = 2  # 1 try + 1 retry
# Below this similarity score the question is treated as out of scope.
# Chosen by checking the scores of tests/test_questions.csv.
MIN_SCORE = 0.22

LEGAL_ADVICE = re.compile(
    r"\b(saman|sue|suing|lawsuit|lawyer|peguam|mahkamah|court|draf surat|"
    r"draft a letter|strong case|menang kes|win (the|my) case)\b",
    re.IGNORECASE,
)

MALAY_WORDS = {
    "saya", "apa", "berapa", "boleh", "ke", "tak", "tidak", "kerja", "nak",
    "macam", "mana", "bila", "adakah", "tolong", "bagi", "siapa", "untuk",
    "kena", "dapat", "majikan", "gaji", "cuti", "kalau", "dah", "ini", "itu",
    "yang", "dan", "di", "masa", "hari", "bolehkah", "sepatutnya", "pergi",
    "terima", "kasih", "sangat", "membantu", "pula", "lagi", "tu", "ni",
    "kat", "dia", "kami", "kita", "ada", "jika", "sudah", "apakah", "berapakah",
    "assalamualaikum", "salam", "sejahtera", "selamat", "pagi", "petang",
    "malam", "hai", "helo", "waalaikumsalam",
}

# Words that show the user is upset, angry or stressed (BM and English).
NEGATIVE = re.compile(
    r"\b(geram|marah|bengang|sedih|kecewa|stres|stress|stressed|tension|tertekan|"
    r"frust|frustrated|teruk|penat|takut|risau|angry|upset|sad|worried|scared|"
    r"unfair|tak adil|hate|benci|fed up|tak guna|tak berguna|bodoh|menyampah|"
    r"melampau|kejam|zalim|sakit hati|suka hati|useless|annoyed|annoying|worst)\b|!!",
    re.IGNORECASE,
)
# Words that show the user is confused by the topic or by an earlier answer.
CONFUSED = re.compile(
    r"\b(tak faham|tidak faham|x faham|tak paham|tak fhm|keliru|pening|confused|"
    r"confusing|don'?t understand|do not understand|not clear)\b|\?\?",
    re.IGNORECASE,
)
# Thanks and greetings that are not a question about the Act.
THANKS = re.compile(
    r"^\W*(terima kasih|thanks?|thank you|tq|tqvm|ok(ay)?|baik)\b",
    re.IGNORECASE,
)
SALAM = re.compile(
    r"^\W*(assalamualaikum|assalamu'?alaikum|salam sejahtera|salam)\b",
    re.IGNORECASE,
)
GREETING = re.compile(
    r"^\W*(hai|hi|hey|hello|helo|selamat (pagi|petang|malam|tengah hari))\b",
    re.IGNORECASE,
)
SMALL_TALK = re.compile(
    f"({THANKS.pattern})|({SALAM.pattern})|({GREETING.pattern})",
    re.IGNORECASE,
)
# Words that mark a message as a follow-up to the previous question.
FOLLOW_UP = re.compile(
    r"\b(kalau|pula|macam mana pula|bagaimana pula|itu|tu|ini|how about|"
    r"what about|what if|and if|is it|it|that|this|them|they)\b",
    re.IGNORECASE,
)
FOLLOW_UP_MAX_WORDS = 8  # longer messages are treated as new questions
# A follow-up that already matches the dataset this well on its own is
# searched on its own; below it, it is joined to the previous question.
FOLLOW_UP_SCORE = 0.35
HISTORY_TURNS = 4  # messages of the conversation passed to Gemini


@dataclass
class Answer:
    text: str
    mode: str  # "llm", "dataset", "out_of_scope", "legal_referral" or "small_talk"
    language: str  # "ms" or "en"
    sources: list[Match] = field(default_factory=list)
    sentiment: str = "neutral"  # "negative", "confused", "positive" or "neutral"


def detect_language(text: str) -> str:
    words = re.findall(r"[a-z]+", text.lower())
    malay = sum(w in MALAY_WORDS for w in words)
    return "ms" if malay >= max(1, len(words) // 5) else "en"


def detect_sentiment(text: str) -> str:
    """Keyword check: "negative", "confused", "positive" or "neutral".
    Gemini is also told to watch for distress that these words miss."""
    if NEGATIVE.search(text):
        return "negative"
    if CONFUSED.search(text):
        return "confused"
    if SMALL_TALK.search(text):
        return "positive"
    return "neutral"


def last_user_question(history: list[dict] | None) -> str | None:
    for msg in reversed(history or []):
        if msg.get("role") == "user":
            return msg["text"]
    return None


def is_follow_up(question: str, history: list[dict] | None) -> bool:
    """A short message that only makes sense with the previous question."""
    if not last_user_question(history):
        return False
    words = re.findall(r"\w+", question)
    return len(words) <= FOLLOW_UP_MAX_WORDS and bool(FOLLOW_UP.search(question))


def is_small_talk(question: str) -> bool:
    """Thanks or a greeting with at most a few extra words, e.g.
    "Terima kasih! Sangat membantu" but not "Hai, berapa hari cuti sakit?"."""
    rest = SMALL_TALK.sub("", question)
    return bool(SMALL_TALK.search(question)) and len(re.findall(r"\w+", rest)) <= 3


@lru_cache(maxsize=1)
def get_retriever() -> Retriever:
    return Retriever()


@lru_cache(maxsize=1)
def get_client():
    """Return a Gemini client, or None if there is no API key."""
    key = os.getenv("GEMINI_API_KEY", "")
    if not key or key == "put-your-key-here":
        return None
    from google import genai
    from google.genai import types

    return genai.Client(
        api_key=key,
        http_options=types.HttpOptions(
            timeout=API_TIMEOUT_MS,
            retry_options=types.HttpRetryOptions(attempts=API_ATTEMPTS),
        ),
    )


def build_prompt(
    question: str, matches: list[Match], lang: str = "en",
    history: list[dict] | None = None, mood: str = "neutral",
) -> str:
    context = "\n\n".join(
        prompts.CONTEXT_ITEM.format(
            question=m.question, answer=m.answer, reference=m.reference
        )
        for m in matches
    )
    recent = (history or [])[-HISTORY_TURNS:]
    conversation = "\n".join(
        f"{'User' if m['role'] == 'user' else 'Assistant'}: {m['text']}" for m in recent
    ) or "(none)"
    return prompts.ANSWER_TEMPLATE.format(
        context=context, conversation=conversation, question=question,
        language=prompts.LANGUAGE_NAME[lang], mood=prompts.MOOD_NOTE[mood],
    )


def ask_llm(
    question: str, matches: list[Match], lang: str = "en",
    history: list[dict] | None = None, mood: str = "neutral",
) -> str | None:
    client = get_client()
    if client is None:
        return None
    from google.genai import types

    try:
        response = client.models.generate_content(
            model=MODEL_NAME,
            contents=build_prompt(question, matches, lang, history, mood),
            config=types.GenerateContentConfig(
                system_instruction=prompts.SYSTEM_PROMPT,
                temperature=TEMPERATURE,
                max_output_tokens=MAX_OUTPUT_TOKENS,
            ),
        )
        return (response.text or "").strip() or None
    except Exception as err:  # network error, quota, bad key...
        print(f"[chatbot] Gemini API failed, using dataset answer: {str(err)[:120]}")
        return None


def get_answer(
    question: str, use_llm: bool = True, history: list[dict] | None = None
) -> Answer:
    """Answer one message. `history` is the earlier chat, oldest first, as
    [{"role": "user" or "assistant", "text": ...}, ...]."""
    question = question.strip()
    lang = detect_language(question)
    mood = detect_sentiment(question)

    # Thanks / greeting with no real question in it.
    if is_small_talk(question):
        if SALAM.search(question):
            reply = prompts.SALAM[lang]
        elif THANKS.search(question):
            reply = prompts.THANKS[lang]
        else:
            reply = prompts.GREETING[lang]
        return Answer(reply, "small_talk", lang, sentiment=mood)

    if LEGAL_ADVICE.search(question):
        return Answer(prompts.LEGAL_REFERRAL[lang], "legal_referral", lang, sentiment=mood)

    # A follow-up is searched together with the previous question.
    matches = get_retriever().search(question, top_k=TOP_K)
    if is_follow_up(question, history) and matches[0].score < FOLLOW_UP_SCORE:
        query = f"{last_user_question(history)} {question}"
        matches = get_retriever().search(query, top_k=TOP_K)
    best = matches[0]
    if best.score < MIN_SCORE or best.category == "Luar Skop":
        return Answer(prompts.OUT_OF_SCOPE[lang], "out_of_scope", lang, matches, mood)

    opening = prompts.OPENING.get(mood, {}).get(lang, "")
    empathy = opening + "\n\n" if opening else ""

    text = ask_llm(question, matches, lang, history, mood) if use_llm else None
    if text:
        return Answer(empathy + text, "llm", lang, matches, mood)

    text = prompts.DATASET_ANSWER[lang].format(
        answer=best.answer, reference=best.reference
    )
    return Answer(empathy + text, "dataset", lang, matches, mood)


if __name__ == "__main__":
    # Quick check from the terminal: python -m src.chatbot
    while True:
        q = input("\nSoalan / Question (Enter to quit): ")
        if not q.strip():
            break
        a = get_answer(q)
        print(f"[{a.mode}] {a.text}")
