"""
pages/1_Resume_Analyzer.py

ResumeX AI — Resume Analyzer page. This is the full primary workflow:

    Upload/paste/photograph resume + paste job description
    -> extract & validate resume text (services.resume_service / vision_service)
    -> optional voice context (services.audio_service)
    -> Gemini structured analysis (services.gemini_service.analyze_resume)
    -> Pandas DataFrames (services.ats_service / keyword_service / bullet_service)
    -> dashboard: KPI row, gauge + bar + radar + donut charts (components.charts)
    -> missing-keywords & bullet-critic editable tables (components.tables)
    -> Recruiter Roast tab
    -> save to SQLite (database.database)
    -> downloadable PDF report (services.report_service)

Every external call (Gemini, SQLite, PDF) is wrapped so a failure
shows a friendly st.error / st.warning instead of crashing the page,
per the project's error-handling requirements.
"""

from __future__ import annotations

import streamlit as st

from components.charts import (
    ats_gauge_chart,
    category_radar_chart,
    category_scores_bar_chart,
    keyword_coverage_chart,
)
from components.metrics import render_kpi_row
from components.sidebar import render_sidebar
from components.tables import render_bullets_table, render_keywords_table
from components.ui import inject_global_css, page_header, card_start, card_end
from database import database as db
from services.ats_service import build_category_scores_df, get_kpi_scores
from services.audio_service import extract_voice_context
from services.bullet_service import build_bullets_df
from services.gemini_service import GeminiServiceError, analyze_resume, generate_roast
from services.job_service import ANALYSIS_MODES, EXPERIENCE_LEVELS
from services.keyword_service import build_keywords_df
from services.report_service import generate_analysis_report
from services.resume_service import extract_text_from_uploaded_file
from services.vision_service import extract_resume_from_image
from utils.session_manager import init_session_state, start_new_analysis
from utils.validators import validate_job_description, validate_resume_text

st.set_page_config(
    page_title="ResumeX AI",
    page_icon="🧠",
    layout="wide",
    initial_sidebar_state="expanded",
)

init_session_state()
inject_global_css()
render_sidebar()
db.init_db()

page_header("🧠 ResumeX AI", "AI-powered resume intelligence for your target job.")

left, right = st.columns(2, gap="large")

with st.form("analyzer_form", clear_on_submit=False):
    with left:
        card_start("Resume")
        resume_input_mode = st.radio(
            "Provide your resume via:",
            options=["Upload PDF", "Paste text", "Camera"],
            horizontal=True,
            key="resume_input_mode",
        )

        uploaded_pdf = None
        pasted_text = ""
        camera_image = None

        if resume_input_mode == "Upload PDF":
            uploaded_pdf = st.file_uploader(
                "Upload your resume (PDF)",
                type=["pdf"],
                help="Text is extracted locally with PyMuPDF before anything is sent to Gemini.",
            )
        elif resume_input_mode == "Paste text":
            pasted_text = st.text_area(
                "Paste your resume text",
                height=200,
                placeholder="Paste the plain text of your resume here...",
                value=st.session_state.resume_text if st.session_state.resume_source == "text" else "",
            )
        else:
            camera_image = st.camera_input("Capture your resume")

        with st.expander("🎙️ Add voice career context (optional)"):
            st.caption(
                "e.g. \"I'm applying for a Python Data Analyst role and have two years "
                "of project experience.\" This gets added as extra context for Gemini."
            )
            audio_note = st.audio_input("Record a short voice note")
        card_end()

    with right:
        card_start("Target Job Description")
        job_description = st.text_area(
            "Paste the job description",
            height=200,
            placeholder="Paste the target job description here...",
            value=st.session_state.job_description,
        )

        jd_col1, jd_col2 = st.columns(2)
        with jd_col1:
            target_job = st.text_input(
                "Target job title",
                value=st.session_state.target_job,
                placeholder="e.g. Data Analyst",
            )
        with jd_col2:
            experience_level = st.selectbox(
                "Experience level",
                options=EXPERIENCE_LEVELS,
                index=EXPERIENCE_LEVELS.index(st.session_state.experience_level),
            )

        analysis_mode = st.selectbox(
            "Analysis mode",
            options=ANALYSIS_MODES,
            index=ANALYSIS_MODES.index(st.session_state.analysis_mode),
            help=(
                "Standard: full scored analysis. Deep ATS Scan: same analysis with the "
                "score breakdown emphasized. Recruiter Roast: adds a dedicated, more "
                "detailed roast breakdown."
            ),
        )
        card_end()

    submitted = st.form_submit_button("🔥 Analyze My Resume", use_container_width=True)

if submitted:
    st.session_state.last_error = None
    st.session_state.job_description = job_description
    st.session_state.target_job = target_job
    st.session_state.experience_level = experience_level
    st.session_state.analysis_mode = analysis_mode

    resume_text = ""
    resume_error: str | None = None

    # --- Step 1: get resume text for whichever input mode was used ---
    if resume_input_mode == "Paste text":
        resume_text = pasted_text
        st.session_state.resume_source = "text"
        st.session_state.resume_file_name = None

    elif resume_input_mode == "Upload PDF":
        if uploaded_pdf is None:
            resume_error = "Please upload a PDF file before analyzing."
        else:
            with st.spinner("Extracting text from your PDF..."):
                result = extract_text_from_uploaded_file(uploaded_pdf)
            if result.success:
                resume_text = result.text
                st.session_state.resume_file_name = uploaded_pdf.name
                st.session_state.resume_source = "pdf"
            else:
                resume_error = result.error

    else:  # Camera
        if camera_image is None:
            resume_error = "Please capture a photo of your resume before analyzing."
        else:
            with st.spinner("Reading your resume photo with Gemini Vision..."):
                vision_result = extract_resume_from_image(camera_image)
            if vision_result.success:
                resume_text = vision_result.text
                st.session_state.resume_source = "camera"
                st.session_state.resume_file_name = None
            else:
                resume_error = vision_result.error

    # --- Step 2: validate resume text ---
    if resume_error is None:
        resume_ok, resume_validation_error = validate_resume_text(resume_text)
        if not resume_ok:
            resume_error = resume_validation_error
        else:
            st.session_state.resume_text = resume_text

    # --- Step 3: validate job description ---
    jd_ok, jd_error = validate_job_description(job_description)

    # --- Step 4: optional voice context (never blocks analysis) ---
    voice_context = ""
    if resume_error is None and jd_ok and audio_note is not None:
        with st.spinner("Transcribing your voice note..."):
            audio_result = extract_voice_context(audio_note)
        if audio_result.success:
            voice_context = audio_result.text
            st.session_state.voice_context = voice_context
        elif audio_result.error:
            st.info(f"Voice context skipped: {audio_result.error}")

    # --- Step 5: run the Gemini analysis ---
    if resume_error:
        st.session_state.last_error = resume_error
        st.error(resume_error)
    elif not jd_ok:
        st.session_state.last_error = jd_error
        st.error(jd_error)
    else:
        analysis_id = start_new_analysis()
        try:
            with st.spinner("Analyzing your resume with Gemini... this can take a few seconds."):
                result = analyze_resume(
                    resume_text=st.session_state.resume_text,
                    job_description=job_description,
                    target_job=target_job,
                    experience_level=experience_level,
                    voice_context=voice_context,
                )

            roast_detail = None
            if analysis_mode == "Recruiter Roast":
                try:
                    with st.spinner("Firing up the recruiter roast..."):
                        roast_detail = generate_roast(
                            st.session_state.resume_text, job_description, target_job, experience_level
                        )
                except GeminiServiceError:
                    pass  # Roast detail is a bonus; the main analysis already has a roast field.

            st.session_state.analysis_result = result
            st.session_state.roast_detail = roast_detail
            st.session_state.ats_score = result.get("ats_score")
            st.session_state.overall_score = result.get("overall_score")
            st.session_state.skills_df = None  # built on render, see below
            st.session_state.analysis_in_progress = False

            saved_id = db.save_analysis(
                resume_name=st.session_state.resume_file_name or "Pasted resume",
                target_job=target_job,
                experience_level=experience_level,
                analysis_result=result,
                analysis_id=analysis_id,
            )
            if saved_id is None:
                st.warning("Analysis complete, but saving to history failed — your results are still shown below.")

            st.success(f"Analysis complete ✅ (id `{analysis_id[:8]}`)")

        except GeminiServiceError as exc:
            st.session_state.last_error = exc.message
            st.session_state.analysis_in_progress = False
            st.error(exc.message)
            if exc.retryable:
                st.caption("This usually resolves on its own — feel free to click Analyze again.")

# ------------------------------------------------------------------
# Dashboard — only rendered once we have a stored analysis result
# ------------------------------------------------------------------
result = st.session_state.get("analysis_result")
if result:
    st.markdown("<div class='rx-divider'></div>", unsafe_allow_html=True)
    st.markdown("### 📊 Results Dashboard")

    kpis = get_kpi_scores(result)
    render_kpi_row(kpis)

    category_df = build_category_scores_df(result)
    keywords_df = build_keywords_df(result)

    chart_col1, chart_col2 = st.columns(2)
    with chart_col1:
        card_start("ATS Score")
        st.plotly_chart(ats_gauge_chart(result.get("ats_score", 0)), use_container_width=True)
        card_end()
    with chart_col2:
        card_start("Category Breakdown")
        st.plotly_chart(category_scores_bar_chart(category_df), use_container_width=True)
        card_end()

    chart_col3, chart_col4 = st.columns(2)
    with chart_col3:
        card_start("Score Shape")
        st.plotly_chart(category_radar_chart(category_df), use_container_width=True)
        card_end()
    with chart_col4:
        card_start("Keyword Coverage")
        st.plotly_chart(keyword_coverage_chart(keywords_df), use_container_width=True)
        card_end()

    tabs = st.tabs(["🎯 Missing Keywords", "📝 Bullet Analyzer", "🔥 Recruiter Roast", "✅ Recommendations"])

    with tabs[0]:
        card_start()
        render_keywords_table(keywords_df)
        card_end()

    with tabs[1]:
        card_start()
        bullets_df = build_bullets_df(result)
        if bullets_df.empty:
            st.info("No specific weak bullet points were flagged — nice work.")
        else:
            render_bullets_table(bullets_df)
        card_end()

    with tabs[2]:
        card_start("Silicon Valley Recruiter Roast")
        st.write(result.get("recruiter_roast", ""))
        roast_detail = st.session_state.get("roast_detail")
        if roast_detail and roast_detail.get("roast_items"):
            st.markdown("<div class='rx-divider'></div>", unsafe_allow_html=True)
            for item in roast_detail["roast_items"]:
                with st.expander(f"🔥 {item.get('roast', '')[:80]}"):
                    st.markdown(f"**Roast:** {item.get('roast', '')}")
                    st.markdown(f"**Why it matters:** {item.get('why_it_matters', '')}")
                    st.markdown(f"**How to fix it:** {item.get('how_to_fix', '')}")
            if roast_detail.get("overall_roast_summary"):
                st.markdown("<div class='rx-divider'></div>", unsafe_allow_html=True)
                st.write(roast_detail["overall_roast_summary"])
        card_end()

    with tabs[3]:
        card_start("Priority Actions")
        for i, action in enumerate(result.get("priority_actions", []), start=1):
            st.markdown(f"**{i}.** {action}")
        card_end()
        card_start("All Recommendations")
        for rec in result.get("recommendations", []):
            st.markdown(f"- {rec}")
        card_end()
        if result.get("final_summary"):
            card_start("Final Verdict")
            st.write(result["final_summary"])
            card_end()

    st.markdown("<div class='rx-divider'></div>", unsafe_allow_html=True)
    try:
        pdf_bytes = generate_analysis_report(
            result,
            resume_name=st.session_state.resume_file_name or "Pasted resume",
            target_job=st.session_state.target_job,
            experience_level=st.session_state.experience_level,
        )
        st.download_button(
            "📄 Download Report (PDF)",
            data=pdf_bytes,
            file_name="resumex_ai_report.pdf",
            mime="application/pdf",
            use_container_width=True,
        )
    except Exception:
        st.warning("Couldn't generate the PDF report right now — the dashboard above is still accurate.")

st.markdown("<div class='rx-divider'></div>", unsafe_allow_html=True)
st.caption("ResumeX AI — see docs/architecture.md for the full system design.")
