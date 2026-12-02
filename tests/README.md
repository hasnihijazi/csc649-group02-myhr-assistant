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

## How to run

```bash
pytest -v                                               # regression checks
python -m tests.run_test_cases --label before --delay 6  # behaviour tests
python -m tests.run_test_cases --ids TC23,TC24 --delay 6 # only some tests
```

`--delay 6` keeps the run under the Gemini free-tier limit (15 requests a
minute). Without it, later answers fall back to the dataset.

## What we found (before the fixes)

| Test type | Before | What failed |
|---|---|---|
| Intent Accuracy | 2/4 | Manglish ("12 hour everyday") and "OT?" were treated as out of scope |
| Response Relevance | 2/3 | "cut my salary because I came late" matched *late salary* instead of deductions (Section 24) |
| Context Retention | 1/3 | The bot has no memory: follow-ups such as "Is it paid?" and "Kalau 3 tahun pula?" lose the topic |
| Sentiment Analysis | 0/6 | No empathy for angry or stressed users, "Terima kasih" is out of scope, slang anger ("tak guna"), a confused user and distress with no emotion words ("anak-anak dah tak cukup makan") are missed |
| Task Completion | 2/3 | "dibuang kerja tanpa sebab" matched *rest breaks* (because of "tanpa") |
| UX | 2/2 | Answers are short, cite the Act and use the user's language |
| Edge Case | 3/4 | Singapore's minimum wage: the bot does not say it only covers Malaysian law |
| **All** | **12/25 (48%)** | 13 failures, passed to the Backend Developer to fix |

Round 2 (TC23-TC25) was written to look for sentiment cases that a simple
fix for round 1 would still miss.

Checks are keyword rules, so they do not judge tone or wording in full; the
UX peer review covers that. Gemini answers vary a little between runs.
