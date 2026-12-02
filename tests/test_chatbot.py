"""Check the chatbot against tests/test_questions.csv.

Run from the project root:
    pytest -v

Two checks for every question:
- test_retrieval: the closest dataset row cites the expected section of the Act
  (in-domain questions), so the right knowledge reaches the model.
- test_answer: the final answer contains every expected keyword. Keywords are
  separated by "|" in the CSV, and the check ignores upper/lower case.

Without GEMINI_API_KEY the chatbot answers from the dataset (in Bahasa Melayu),
so an English keyword such as "60 days" cannot appear. Those cases are skipped,
not failed, and pass once the key is set.
"""

import csv
import re
from pathlib import Path

import pytest

from src.chatbot import get_answer, get_retriever

CASES = list(
    csv.DictReader(open(Path(__file__).parent / "test_questions.csv", encoding="utf-8"))
)


def sections(reference: str) -> set:
    """'Seksyen 18, 19(1)' -> {'18', '19'}; ignores sub-section brackets."""
    without_brackets = re.sub(r"\([^)]*\)", "", reference)
    return set(re.findall(r"\d+[A-Z]*", without_brackets))


@pytest.mark.parametrize(
    "case", [c for c in CASES if c["Type"] == "in-domain"], ids=lambda c: c["Question"][:40]
)
def test_retrieval(case):
    best = get_retriever().search(case["Question"], top_k=1)[0]
    assert sections(case["Reference"]) & sections(best.reference), (
        f"expected {case['Reference']}, retrieved {best.reference}: {best.question}"
    )


@pytest.mark.parametrize("case", CASES, ids=lambda c: c["Question"][:40])
def test_answer(case):
    answer = get_answer(case["Question"])
    text = answer.text.lower()
    missing = [k for k in case["Expected_Keywords"].split("|") if k.lower() not in text]

    if case["Type"] == "out-of-domain":
        assert answer.mode == "out_of_scope"
    if case["Type"] == "legal-advice":
        assert answer.mode == "legal_referral"

    if missing and answer.mode == "dataset" and answer.language == "en":
        pytest.skip("English answer needs the Gemini API (set GEMINI_API_KEY)")
    assert not missing, f"missing {missing} in [{answer.mode}] {answer.text}"
