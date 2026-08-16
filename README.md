$ whoami
> ResumeX AI

$ cat tagline.txt
> "Your AI Resume. Your Brutal Recruiter."
🧠 ResumeX AI

AI-powered resume intelligence for your target job — an ATS analyzer, skill-gap detector, bullet-point rewriter, and (if you dare) a witty Silicon Valley recruiter roast, built on Streamlit + Google Gemini.

Build status: Complete (Phases 1–10) — full working MVP: real resume parsing, Gemini-powered analysis, interactive dashboard, SQLite history, analytics, and a downloadable PDF report.

✨ Features (target — see roadmap for current status)
📄 Resume input via PDF upload, pasted text, or camera capture
🎯 ATS score (0–100) broken down by keywords, skills, experience, projects, formatting
🧩 Missing-keyword and skill-gap detection vs. a target job description
📝 Bullet-point critic with AI-rewritten, higher-impact versions
🔥 "Silicon Valley Recruiter Roast" — humorous but constructive feedback
🎙️ Optional voice context via st.audio_input
📊 Interactive Plotly dashboard (gauges, bar charts, radar chart)
🗂️ Local analysis history backed by SQLite
📄 One-click downloadable PDF report
📸 Screenshots

Resume Analyzer — input form Show Image Upload a PDF, paste your resume, or use the camera; paste the target job description and pick your experience level and analysis mode.

Results Dashboard — live Gemini analysis Show Image ATS gauge, KPI row, and category breakdown, all generated from a real Gemini API call.

Missing Keywords — with editable table and PDF export Show Image Matched vs. missing skills by category and importance, plus the tabs for Bullet Analyzer, Recruiter Roast, and Recommendations, and the one-click PDF report download.

🏗️ Architecture
User
Streamlit UI
Input Processing
Pandas Pipeline
Gemini AI Engine
Analysis Engines
SQLite
Dashboard
PDF Report

Full system design lives in docs/architecture.md and docs/technical_design.md.

🧰 Technology Stack
Layer	Tech
Frontend/UI	Streamlit, custom CSS
Backend	Python
AI	Google Gemini API (google-genai)
Data	Pandas, NumPy
Visualization	Plotly
Resume parsing	PyMuPDF
Database	SQLite
PDF report	ReportLab
Config	python-dotenv (local), st.secrets (cloud)
Deployment	Streamlit Community Cloud
🚀 Installation
bash
git clone https://github.com/<your-username>/ai-resume-critic.git
cd ai-resume-critic
python -m venv .venv && source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt
🔑 Environment Variables

Copy the example file and add your own Gemini API key — never commit .env:

bash
cp .env.example .env
GEMINI_API_KEY=your_key_here

Get a key from Google AI Studio. By default the app calls gemini-2.5-flash; override with a GEMINI_MODEL env var / secret if you want a different Gemini model.

▶️ Running Locally
bash
streamlit run app.py
☁️ Deployment (Streamlit Community Cloud)
Push this repo to GitHub (.env is git-ignored automatically).
Create a new app at share.streamlit.io, pointing at app.py.
In App settings → Secrets, add:
toml
   GEMINI_API_KEY = "your_key_here"
Deploy. 

Live app: https://resume-critic-ai.streamlit.app/Resume_Analyzer

📁 Project Structure
ai-resume-critic/
├── app.py
├── requirements.txt
├── README.md
├── .gitignore
├── .env.example
├── pages/
│   ├── 1_Resume_Analyzer.py
│   ├── 2_History.py
│   ├── 3_Analytics.py
│   ├── 4_Settings.py
│   └── 5_About.py
├── services/
│   ├── gemini_service.py
│   ├── resume_service.py
│   ├── job_service.py
│   ├── ats_service.py
│   ├── keyword_service.py
│   ├── bullet_service.py
│   ├── vision_service.py
│   ├── audio_service.py
│   └── report_service.py
├── components/
│   ├── sidebar.py
│   ├── ui.py
│   ├── metrics.py
│   ├── charts.py
│   └── tables.py
├── utils/
│   ├── validators.py
│   ├── text_cleaner.py
│   └── session_manager.py
├── database/
│   ├── database.py
│   └── models.py
├── prompts/
│   ├── ats_prompt.txt
│   ├── recruiter_prompt.txt
│   ├── keyword_prompt.txt
│   ├── bullet_prompt.txt
│   └── vision_prompt.txt
├── data/sample_data/
├── docs/
│   ├── architecture.md
│   └── technical_design.md
└── assets/screenshots/
🧩 System Design

See docs/architecture.md for the Mermaid diagram and docs/technical_design.md for data flow, prompt architecture, session-state design, and error handling.

🗺️ Roadmap
 Phase 1 — Project structure + Streamlit UI shell
 Phase 2 — Resume parser (PyMuPDF) + validation
 Phase 3 — Gemini service (services/gemini_service.py)
 Phase 4 — ATS / keyword / bullet analysis engines
 Phase 5 — Pandas pipeline + Plotly visualizations
 Phase 6 — Vision (camera) + Audio (voice context) multimodal AI
 Phase 7 — SQLite persistence + History page
 Phase 8 — PDF report generation (ReportLab)
 Phase 9 — Docs polish + architecture diagrams
 Phase 10 — End-to-end testing + deployment prep
🔮 Future Improvements
Multi-resume comparison mode
LinkedIn profile import
Company-specific ATS heuristics (Workday, Greenhouse, Taleo)
🧪 Testing

Verified during development (no Gemini API key required for most of this — mocked at the client boundary where noted):

All modules import and compile cleanly (python -m py_compile).
The full multipage app boots and every route returns HTTP 200 with a clean server log (streamlit run app.py).
services/resume_service.py was run against real generated PDFs: a valid text resume, an empty PDF, an image-only (scanned) PDF, and a corrupted file — each produced the correct success/friendly-error outcome.
services/gemini_service.py's prompt loading, JSON-fence stripping, malformed-JSON retry path, and response validation were unit-tested, plus a fully mocked analyze_resume() call exercising the whole request → parse → validate pipeline.
services/ats_service.py, keyword_service.py, and bullet_service.py were run against a realistic analysis result and produce correctly shaped DataFrames.
database/database.py was exercised end-to-end: init, save, list, get, delete, and both analytics aggregate queries.
services/report_service.py was used to generate a real PDF, which was rasterized and visually inspected for correct layout and score coloring.

Not yet run against a live Gemini API key in this environment — the actual model responses (scores, roast tone, keyword accuracy) should be spot-checked once you add your own GEMINI_API_KEY.

Update: confirmed working against a live Gemini API key — see the screenshots above, showing a real analysis (ATS 65/100, category breakdown across Formatting/Technical Skills/Keyword Match/Experience/Projects).

👤 Author

Built by Gopi — Third-year CSE student, VVIT, exploring AI product engineering.

📄 License

MIT — see LICENSE.
