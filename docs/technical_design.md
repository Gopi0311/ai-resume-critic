# ResumeX AI — Technical Design

> Status: all phases below are implemented. Section headers keep their
> original "(Phase N)" labels for traceability back to the build plan.

## 1. Data flow

1. User submits the analyzer form (`pages/1_Resume_Analyzer.py`) with a
   resume (PDF / pasted text / camera) and a job description.
2. **(Phase 2)** `services/resume_service.py` extracts and cleans text via
   PyMuPDF (`utils/text_cleaner.py`), validates minimum content
   (`utils/validators.py`), and rejects empty/corrupted/image-only PDFs
   with a friendly `st.error`.
3. **(Phase 3)** `services/gemini_service.py` sends the cleaned resume +
   job description + target job + experience level to Gemini using a
   system instruction ("Senior technical recruiter and ATS optimization
   specialist") and requests structured JSON output.
4. **(Phase 4)** The raw Gemini JSON is validated and passed to
   `ats_service.py`, `keyword_service.py`, `bullet_service.py` for
   scoring and structuring.
5. **(Phase 5)** Structured results become Pandas DataFrames
   (`skills_df`, `keywords_df`, `bullets_df`, `category_scores_df`),
   which feed the Plotly charts in `components/charts.py`.
6. **(Phase 7)** The analysis (scores + metadata, not raw resume text)
   is saved to SQLite via `database/database.py`.
7. **(Phase 8)** `services/report_service.py` renders a ReportLab PDF
   from the same structured result for download.

## 2. Gemini API integration & prompt architecture

- One module (`services/gemini_service.py`) owns all AI calls — no
  direct API calls from UI code.
- Dedicated functions per concern: `analyze_resume`,
  `calculate_ats_score`, `extract_keywords`, `analyze_skill_gap`,
  `analyze_bullets`, `generate_roast`, `generate_recommendations`,
  `analyze_resume_image`, `analyze_audio_context`.
- Prompt templates live in `prompts/*.txt` and are formatted with
  dynamic context (resume text, job description, target job, experience
  level) rather than hardcoded strings, so prompts can be iterated on
  without touching Python code.
- Responses are requested as structured JSON and validated before use;
  malformed output triggers a retry-able `st.error`, never a crash and
  never a fabricated fallback result.

## 3. Session state design

`utils/session_manager.py` is the single source of truth for
`st.session_state` keys (see `DEFAULT_STATE`). Rules:

- Every key the app reads must be initialized by `init_session_state()`
  before any page logic runs.
- Raw user inputs (resume text, job description, target job, experience
  level) are kept separate from analysis-derived state (scores,
  DataFrames), so `reset_analysis_state()` can re-run analysis without
  forcing the user to retype anything.
- `start_new_analysis()` mints a UUID per run, used for both the SQLite
  primary key **(Phase 7)** and PDF report filenames **(Phase 8)**.

## 4. Pandas pipeline

Gemini's structured JSON → Python validation → four DataFrames
(skills, keywords, bullet analysis, category scores) → cleaning →
Plotly. Each DataFrame has a fixed schema so chart code never has to
guess column names.

## 5. Database design **(Phase 7)**

`database/database.py` will store, per analysis: analysis ID, resume
name, target job, ATS score, keyword score, skills score, and a
creation timestamp. Raw resume text is intentionally **not** persisted
to avoid storing sensitive personal data unnecessarily.

## 6. Error handling

Centralized principles used across every phase:

- Never crash on user mistakes (empty resume, empty JD, invalid PDF,
  unsupported audio format, malformed AI JSON, DB errors, network
  errors, rate limits).
- Use `st.error` / `st.warning` / `st.info` consistently, never raw
  tracebacks.
- Never include API keys or secrets in any error message or log line.
- Allow retry after any AI or network failure rather than dead-ending
  the user.

## 7. Deployment architecture

- Target: Streamlit Community Cloud.
- Config: `.env` + `python-dotenv` locally, `st.secrets` in the cloud —
  `services/*` and `pages/4_Settings.py` check both without ever
  printing the key value.
- No Docker, no external database server — SQLite file + Streamlit's
  own runtime keep the deployment footprint minimal.
