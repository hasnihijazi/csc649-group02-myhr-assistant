"""MyHR Assistant backend: get_answer() is the one function the app calls.

Pipeline:
1. Detect the language of the question (Bahasa Melayu or English).
2. If the user asks for legal advice (sue, draft a summons...), refer them on.
3. Search the dataset for the most similar Q&A pairs.
4. If nothing is similar enough, say the question is outside our scope.
5. Otherwise put the pairs and the question in a prompt and ask Gemini.
   Without an API key (or if the API fails), reply with the best dataset answer.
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
}


@dataclass
class Answer:
    text: str
    mode: str  # "llm", "dataset", "out_of_scope" or "legal_referral"
    language: str  # "ms" or "en"
    sources: list[Match] = field(default_factory=list)


def detect_language(text: str) -> str:
    words = re.findall(r"[a-z]+", text.lower())
    malay = sum(w in MALAY_WORDS for w in words)
    return "ms" if malay >= max(1, len(words) // 5) else "en"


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


def build_prompt(question: str, matches: list[Match]) -> str:
    context = "\n\n".join(
        prompts.CONTEXT_ITEM.format(
            question=m.question, answer=m.answer, reference=m.reference
        )
        for m in matches
    )
    return prompts.ANSWER_TEMPLATE.format(context=context, question=question)


def ask_llm(question: str, matches: list[Match]) -> str | None:
    client = get_client()
    if client is None:
        return None
    from google.genai import types

    try:
        response = client.models.generate_content(
            model=MODEL_NAME,
            contents=build_prompt(question, matches),
            config=types.GenerateContentConfig(
                system_instruction=prompts.SYSTEM_PROMPT,
                temperature=TEMPERATURE,
                max_output_tokens=MAX_OUTPUT_TOKENS,
            ),
        )
        return (response.text or "").strip() or None
    except Exception as err:  # network error, quota, bad key...
        print(f"[chatbot] Gemini API failed, using dataset answer: {err}")
        return None


def get_answer(question: str, use_llm: bool = True) -> Answer:
    question = question.strip()
    lang = detect_language(question)

    if LEGAL_ADVICE.search(question):
        return Answer(prompts.LEGAL_REFERRAL[lang], "legal_referral", lang)

    matches = get_retriever().search(question, top_k=TOP_K)
    best = matches[0]
    if best.score < MIN_SCORE or best.category == "Luar Skop":
        return Answer(prompts.OUT_OF_SCOPE[lang], "out_of_scope", lang, matches)

    text = ask_llm(question, matches) if use_llm else None
    if text:
        return Answer(text, "llm", lang, matches)

    text = prompts.DATASET_ANSWER[lang].format(
        answer=best.answer, reference=best.reference
    )
    return Answer(text, "dataset", lang, matches)


if __name__ == "__main__":
    # Quick check from the terminal: python -m src.chatbot
    while True:
        q = input("\nSoalan / Question (Enter to quit): ")
        if not q.strip():
            break
        a = get_answer(q)
        print(f"[{a.mode}] {a.text}")
