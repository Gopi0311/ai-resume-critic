# ResumeX AI — Architecture

## High-level flow

```mermaid
flowchart LR
    U[User] --> UI[Streamlit UI]
    UI --> IP[Input Processing<br/>PyMuPDF / validators]
    IP --> PD[Pandas Pipeline]
    PD --> AI[Gemini AI Engine]
    AI --> AE[Analysis Engines<br/>ATS / Keyword / Bullet / Roast]
    AE --> DB[(SQLite)]
    AE --> DASH[Dashboard<br/>Plotly + Streamlit]
    DASH --> PDF[PDF Report<br/>ReportLab]
    DB --> HIST[Analysis History page]
```

## Layer responsibilities

| Layer | Modules | Responsibility |
|---|---|---|
| UI | `app.py`, `pages/*.py`, `components/*.py` | Rendering, forms, session_state wiring |
| Input processing | `services/resume_service.py`, `utils/text_cleaner.py`, `utils/validators.py` | PDF → clean text, input validation |
| AI engine | `services/gemini_service.py`, `prompts/*.txt` | All Gemini calls, structured JSON output |
| Analysis | `services/ats_service.py`, `keyword_service.py`, `bullet_service.py` | Turn raw Gemini output into scored, structured data |
| Data pipeline | Pandas (inside analysis services) | DataFrames for skills, keywords, bullets, category scores |
| Visualization | `components/charts.py`, `components/metrics.py` | Plotly gauges/bars/radar, KPI cards |
| Persistence | `database/database.py`, `database/models.py` | SQLite schema + CRUD for analysis history |
| Reporting | `services/report_service.py` | ReportLab PDF export |

## Status

All layers above are implemented. See `README.md` → Testing for what
has been verified in this environment (everything except live Gemini
API responses, which need your own `GEMINI_API_KEY` to exercise).
