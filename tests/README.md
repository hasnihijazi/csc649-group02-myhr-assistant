# Tests

Two layers of tests: fast regression checks, and chatbot behaviour tests that
follow the Class 4 guide (Testing a ChatBot).

| File | Description |
|------|-------------|
| `test_questions.csv` | 26 sample questions with expected keywords and the section of the Act |
| `test_chatbot.py` | pytest checks: right section retrieved, and keywords in the answer |
| `test_cases.csv` | 25 behaviour test cases: Intent Accuracy, Response Relevance, Context Retention (multi-turn), Sentiment Analysis, Task Completion, UX and Edge Case |
| `run_test_cases.py` | Runs the test cases like a real user and writes a Pass/Fail table |
| `results/before.md` | Round 1, before the fixes (12/22 passed) |
| `results/sentiment-before.md` | Round 2: 3 harder sentiment tests, before the fixes (0/3 passed) |
| `results/after.md` | All 25 tests after the fixes (25/25 passed) |
| `ux_peer_review.md` | Form and tasks for the UX peer review by students from other groups (scores 1-5); the results are in the presentation slides |

## How to run

```bash
pytest -v                                              # regression checks
python -m tests.run_test_cases --label after --delay 6  # behaviour tests
python -m tests.run_test_cases --ids TC23,TC24 --delay 6  # only some tests
```

`--delay 6` keeps the run under the Gemini free-tier limit (15 requests a
minute). Without it, later answers fall back to the dataset.

## What we found

| Test type | Before | After | What failed, and the fix |
|---|---|---|---|
| Intent Accuracy | 2/4 | 4/4 | Manglish ("12 hour everyday") and "OT?" were out of scope: added missing words to the English-Malay glossary |
| Response Relevance | 2/3 | 3/3 | "cut my salary because I came late" matched *late salary*: "late" no longer maps to wage payment dates |
| Context Retention | 1/3 | 3/3 | The bot had no memory: the app now sends the chat history, and short follow-ups are searched with the previous question |
| Sentiment Analysis | 0/6 | 6/6 | Round 1: no empathy for angry users, "Terima kasih" was out of scope: added mood detection, an empathy line and a reply to thanks. Round 2: slang anger ("tak guna"), a confused user and distress with no emotion words ("anak-anak dah tak cukup makan") were missed: more anger words, a "confused" mood, phrases such as "tak dapat gaji", and Gemini is told the user's mood |
| Task Completion | 2/3 | 3/3 | "dibuang kerja tanpa sebab" matched *rest breaks* (because of "tanpa"): fixed the glossary |
| UX | 2/2 | 2/2 | Answers are short, cite the Act and use the user's language |
| Edge Case | 3/4 | 4/4 | Singapore's minimum wage: the bot now says it only covers Malaysian law |
| **All** | **12/25 (48%)** | **25/25 (100%)** | |

Round 2 (TC23-TC25) was written after round 1 was fixed, to look for what the
first sentiment fix still missed.

Checks are keyword rules, so they do not judge tone or wording in full; the
UX peer review covers that. Gemini answers vary a little between runs.
