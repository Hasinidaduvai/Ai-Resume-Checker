# 🎯 AI Hiring Intelligence Engine

> Company Intent → Candidate Intent → Hiring Success

Not a resume parser. Not a keyword-matching search tool. A system that
decodes what a company *actually* wants, verifies what a candidate
*actually* offers (with evidence), and ranks candidates by predicted
fit across multiple explainable signals — not just JD keyword overlap.

## Architecture

```
JOB DESCRIPTION                     CANDIDATE PROFILE
      │                                    │
      ▼                                    ▼
Job Intent Engine (Ph.1)        Candidate Intelligence Engine (Ph.2)
      │                                    │
      │              ┌─────────────────────┘
      │              ▼
      │      Skill Graph Engine (Ph.3) — hidden-gem detector
      │              │
      │              ▼
      │      Archetype Engine (Ph.4) — Builder/Researcher/Architect
      │              │
      └──────┬───────┘
             ▼
   Multi-Signal Matching (Ph.5)
             │
             ▼
   Predictive Ranking (Ph.6) — transparent weighted-sum score
             │
             ▼
   Explainability Layer (Ph.7) — reasons + risks per candidate
```

## Project layout

```
hiring-engine/
├── backend/
│   ├── models.py          Pydantic request/response schemas
│   ├── taxonomy.py         Skill taxonomy + adjacency graph loader
│   ├── job_intent.py       Phase 1: Job Intent Engine
│   ├── candidate_intel.py  Phase 2: Candidate Intelligence Engine
│   ├── skill_graph.py      Phase 3: Skill Graph / hidden-gem engine
│   ├── archetype.py        Phase 4: Builder/Researcher/Architect classifier
│   ├── matching.py         Phase 5-6: Multi-signal matching + ranking
│   ├── explain.py          Phase 7: Explainability layer
│   ├── resume_parser.py    Bulk resume upload: PDF/DOCX/TXT text extraction
│   └── main.py             FastAPI app (REST API)
├── frontend/
│   └── app.py              Streamlit demo UI (the "Job Reality Detector" screen)
├── data/
│   ├── skill_graph.json    Skill taxonomy, adjacency graph, keyword banks
│   └── sample_request.json Example payload for the /match endpoint
├── tests/
│   └── verify_fix.py       Sanity-check script for the core pipeline
└── requirements.txt
```

## Design decisions (and why)

- **No trained ranker (LightGBM/XGBoost).** The original plan calls for
  one, but there's no labeled historical hiring-outcome data available
  at hackathon time. Faking a "trained model" on synthetic labels would
  be dishonest in a demo. Instead, `matching.py` uses a **transparent,
  tunable weighted-sum formula** over the same fit signals — which is
  more defensible to judges and directly feeds the explainability layer.
  Swap in a real ranker later by replacing `rank_candidates()` once you
  have labeled outcomes (hired / not hired, performance ratings, etc).
- **TF-IDF instead of a downloaded embedding model** for `semantic_fit`
  and `goal_fit`. This avoids a network dependency on Hugging Face model
  weights at demo time (great when you're on flaky venue wifi). If you
  have internet access and want higher-quality semantic matching, swap
  `TfidfVectorizer` in `matching.py` for `sentence-transformers`
  (e.g. `all-MiniLM-L6-v2` or `BGE-small`) — the rest of the pipeline
  doesn't need to change.
- **Rule/keyword-based extraction** (skills, archetypes, hidden intent)
  instead of an LLM call. This keeps the whole engine fast, free, and
  offline-runnable, which matters a lot for live demos. If you have an
  LLM API budget, the highest-leverage upgrade is swapping
  `job_intent.py`'s extraction functions for LLM-based structured
  extraction (the taxonomy/schema stays the same either way).

## Setup

```bash
cd hiring-engine
python -m venv venv && source venv/bin/activate   # optional but recommended
pip install -r requirements.txt
```

## Run the demo UI (recommended for judges)

```bash
streamlit run frontend/app.py
```

Opens a browser UI with:
1. An editable job description box
2. **Bulk resume upload** — drag in multiple PDF/DOCX/TXT resumes at once;
   text is auto-extracted, candidate names are guessed from filenames, and
   every field stays editable before you run the engine
3. A **"Job Reality Detector"** bar chart showing decoded hidden hiring intent
4. An explainable, ranked shortlist with per-signal breakdowns, reasons, and risks

## Bulk resume upload

`backend/resume_parser.py` extracts plain text from uploaded resumes so
they can flow straight into the Candidate Intelligence Engine:

- **Supported formats:** `.pdf`, `.docx`, `.txt`
- **Pure Python** (`pypdf` + `python-docx`) — no system dependencies like
  poppler or LibreOffice, so it installs cleanly from `requirements.txt`
- **Fails gracefully per-file** — a bad/scanned PDF in a batch of 20 won't
  crash the other 19; failures are reported with a reason
- **Name guessing** from the filename (e.g. `john_doe_resume_2024.pdf` →
  "John Doe"), always editable before running the match

Also available as a REST endpoint:

```bash
curl -X POST http://localhost:8000/parse-resumes \
  -F "files=@resume1.pdf" -F "files=@resume2.docx"
```

## Run the REST API

```bash
uvicorn backend.main:app --reload
```

Interactive API docs: http://localhost:8000/docs

### Example: full pipeline

```bash
curl -X POST http://localhost:8000/match \
  -H "Content-Type: application/json" \
  -d @data/sample_request.json
```

### Example: just the Job Intent Engine

```bash
curl -X POST http://localhost:8000/analyze-job \
  -H "Content-Type: application/json" \
  -d '{"job_description": "Senior AI Engineer\nRequired: Python, RAG, AWS\nBuild scalable AI products."}'
```

## Extending the skill taxonomy

All skills, the skill-adjacency graph (for hidden-gem detection), and
keyword banks (for role archetypes, Builder/Researcher/Architect, and
hidden hiring intent categories) live in `data/skill_graph.json`. Add
new skills or relationships there — no code changes needed.

## The 30-second pitch

> Traditional hiring systems match resumes to job descriptions. Our
> system first discovers what the company actually wants through a Job
> Intent Engine, then verifies what candidates actually know through a
> Candidate Intelligence Engine. We rank candidates using semantic fit,
> credibility, growth trajectory, hiring intent, and hidden skill
> potential — identifying who's most likely to succeed, not just who
> matches the most keywords.
