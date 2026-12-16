# MyHR Assistant & Legal Hub Chatbot

A chatbot that answers questions about Malaysia's Employment Act 1955 (working hours, leave, wages, overtime, termination and more) for employees and employers, using a custom Q&A dataset and an LLM.

> **Disclaimer:** This chatbot gives general information only. It is **not** legal advice. For your own case, contact the Labour Department (JTKSM) or a qualified lawyer.

CSC649 Special Topics in Computer Science, Group 02.

## Team

| Name | GitHub username | Role |
|------|-----------------|------|
| Nur Hasni Binti Mohamad Hijazi | [@hasnihijazi](https://github.com/hasnihijazi) | Project Leader |
| Nurhidayah Binti Md Yunus | [@nurhidayahyunus](https://github.com/nurhidayahyunus) | Frontend Developer |
| Nur Ashratul Aininajwa Binti Abidin | [@nurashratulaininajwa](https://github.com/nurashratulaininajwa) | Backend Developer / Model Integrator |
| Nurfarihin Binti Abdul Aziz | [@nurfarihinaziz](https://github.com/nurfarihinaziz) | Domain Specialist |

## Domain and dataset

- **Domain:** Employment law (HR), Malaysia's Employment Act 1955
- **Dataset:** [`data/akta_kerja_qa.csv`](data/akta_kerja_qa.csv), 34 question-answer pairs with columns `Question`, `Answer`, `Category`, `Reference`
- **Sources:** see [`data/README.md`](data/README.md)

## Architecture

![System architecture](docs/architecture.png)

The chatbot uses Retrieval-Augmented Generation (RAG): it retrieves the most similar Q&A pairs from our dataset, adds them to the prompt as context, and the LLM writes the answer from that context.

1. The user asks a question in the chat interface (`app/`).
2. `get_answer()` in `src/chatbot.py` searches the custom dataset for the most similar Q&A pairs.
3. If no pair is similar enough, the chatbot politely says the question is outside its scope.
4. Otherwise, the retrieved Q&A pairs and the question are put into a prompt with the system rules.
5. The LLM API writes the answer, which is shown with the section of the Act and the disclaimer.

The editable source of the diagram is [`docs/architecture.svg`](docs/architecture.svg).

## Model

- **Model / API:** Google Gemini API (`google-genai` package), model `gemini-3.5-flash-lite`. The model name can be changed with `GEMINI_MODEL` in `.env`.
- **Why:** It is fast, its free tier is enough for a class project, and it answers well in both Bahasa Melayu and English. The model is not downloaded, so no large files go into the repository.
- **Parameters** (in `src/chatbot.py`):

| Parameter | Value | Purpose |
|-----------|-------|---------|
| `temperature` | 0.2 | Low, so answers stay close to the dataset and do not invent facts |
| `max_output_tokens` | 512 | Keeps answers short |
| `TOP_K` | 3 | Number of similar Q&A pairs from the dataset put into the prompt |
| `MIN_SCORE` | 0.22 | Below this similarity score the question is treated as out of scope |
| `API_TIMEOUT_MS` / `API_ATTEMPTS` | 20000 / 2 | Each API call stops after 20 seconds and is tried twice; if it still fails, the best dataset answer is shown instead |

- **Retrieval:** TF-IDF on character n-grams with cosine similarity (scikit-learn), in `src/retriever.py`. English questions are first expanded with Malay keywords, because the dataset is in Bahasa Melayu.

## Project structure

| Path | Contents |
|------|----------|
| `data/` | Custom dataset and notes on its sources |
| `src/` | Backend: model or API integration, retrieval, prompt templates |
| `app/` | Frontend: the user interface |
| `tests/` | Test questions with expected answers, and a script to check them |
| `docs/` | Architecture diagram, slides (PDF), meeting notes, screenshots |

## How to run

```bash
# 1. Clone the repository
git clone https://github.com/hasnihijazi/csc649-group02-myhr-assistant.git
cd csc649-group02-myhr-assistant

# 2. Create a virtual environment and install packages
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt

# 3. Set up your API key
cp .env.example .env             # then put your real key in .env

# 4. Start the app (opens http://localhost:8501; press Ctrl+C to stop)
streamlit run app/app.py
```

## Tests

Run these from the project root with the virtual environment active.

```bash
# Unit tests
pytest

# Full test cases against the Gemini API (results go to tests/results/)
python -m tests.run_test_cases --label after --delay 5
```

`--delay 5` waits 5 seconds between messages so the Gemini free tier (15 requests a minute) is not used up.

Two students from other groups reviewed the chatbot's user experience (scores 1-5, using the tasks in [`tests/ux_peer_review.md`](tests/ux_peer_review.md)). **Average UX score: 4.9 / 5** (Ease of use 5.0, Clarity 5.0, Engagement 5.0, Empathy 4.5, Flow smoothness 5.0). The full results are in the presentation slides.

## Demo

- **Demo video:** [Watch on Google Drive](https://drive.google.com/file/d/1p43V9xpwpey72AH4KREUJ023LtCjFDCj/view?usp=sharing)

## Limitations

- Covers only the Employment Act 1955 as amended in 2022. It does not cover Sabah and Sarawak labour ordinances or other laws.
- Answers depend on the dataset. Questions outside it may get a general or incomplete answer.
- The dataset is small (34 Q&A pairs). A topic that is not in it gets a vague "I am not sure" answer or is treated as out of scope.
- Retrieval matches words, not meaning. In the first test run, short or English slang questions were rejected as out of scope ("OT?", "12 hour everyday, is this legal ah?"), and two questions got "I am not sure" although the dataset has the answer (TC06 salary deductions, TC14 unfair dismissal), because the wording shared few words with the Malay pairs. These now pass, but new slang or English words that are not in the glossary in `src/retriever.py` may still miss the right pair.
- Follow-up questions depend on the previous turn. Without conversation history, "Kalau 3 tahun pula?" was answered about annual leave instead of the notice period (TC10). The bot only joins a short follow-up to the question just before it, so a follow-up about a topic from several turns earlier may lose its context.
- Empathy depends on detecting the user's mood. Before the fix, angry or distressed users got a plain answer with no empathy, and one distressed user with no emotion words was told the question was out of scope (TC25). Mood is now detected by keywords plus Gemini, which can still miss sarcasm or unusual wording.
- If the Gemini API is down or the free tier limit (15 requests a minute) is reached, the bot shows the closest dataset answer as it is. That answer may not fit the exact question or the user's language.
- The test set has 25 cases, and each was run once. A PASS means the answer contains the expected keywords (for example "45" or "JTK"), not that a person checked it. Gemini's answers can change between runs, so the 100% result in [`tests/results/after.md`](tests/results/after.md) (up from 48%, 12/25, before the fixes; see [`tests/README.md`](tests/README.md)) does not guarantee every real question is answered correctly.

## GenAI use

This project is at Tahap 3 (Kolaborasi Hibrid, 31–60%) in the FSKM GenAI guide. We used Claude to help review code and to debug. Every member reviewed, tested and committed their own part, and can explain it.

The Gemini API inside the chatbot is part of the system itself (see [Model](#model)), not a tool used to build it.

The FSKM GenAI declaration is completed at https://kbg-pelajar-fskm.web.app.
