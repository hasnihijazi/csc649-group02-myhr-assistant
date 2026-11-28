# MyHR Assistant & Legal Hub Chatbot

A chatbot that answers questions about Malaysia's Employment Act 1955 (working hours, leave, wages, overtime, termination and more) for employees and employers, using a custom Q&A dataset and an LLM.

> **Disclaimer:** This chatbot gives general information only. It is **not** legal advice. For your own case, contact the Labour Department (JTKSM) or a qualified lawyer.

CSC649 Special Topics in Computer Science, Group 02.

## Team

| Name | GitHub username | Role |
|------|-----------------|------|
| Nur Hasni Binti Mohamad Hijazi | [@hasnihijazi](https://github.com/hasnihijazi) | Project Leader |
| _Name_ | _username_ | Frontend Developer |
| _Name_ | _username_ | Backend Developer / Model Integrator |
| _Name_ | _username_ | Domain Specialist |

## Domain and dataset

- **Domain:** Employment law (HR), Malaysia's Employment Act 1955
- **Dataset:** [`data/akta_kerja_qa.csv`](data/akta_kerja_qa.csv), _N_ question-answer pairs with columns `Question`, `Answer`, `Category`, `Reference`
- **Sources:** see [`data/README.md`](data/README.md)

## Architecture

```
User question
     │
     ▼
Frontend (app/)  ──►  Retrieval (src/)  ──►  Top matching Q&A pairs from data/
                           │
                           ▼
                 Prompt = instructions + retrieved Q&A + question
                           │
                           ▼
                        LLM API
                           │
                           ▼
               Answer + section reference + disclaimer
```

_Add the final diagram to `docs/` and link it here._

## Model

- **Model / API:** _to be decided by the Backend Developer (for example Google Gemini API)_
- **Why:** _reason_
- **Parameters:** _model name, temperature, max tokens_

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

# 4. Start the app
# (command to be added by the Frontend Developer)
```

## Tests

```bash
# (command to be added by the Project Leader)
```

## Demo

_Link to the demo video and screenshots._

## Limitations

- Covers only the Employment Act 1955 as amended in 2022. It does not cover Sabah and Sarawak labour ordinances or other laws.
- Answers depend on the dataset. Questions outside it may get a general or incomplete answer.
- _Add mistakes found during testing._

## GenAI use

_Which tools were used, by whom, and for what (Tahap 3: Kolaborasi Hibrid). The FSKM GenAI declaration is completed at https://kbg-pelajar-fskm.web.app._
