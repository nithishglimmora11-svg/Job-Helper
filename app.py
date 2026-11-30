"""
Job Application Helper - Streamlit app (redesigned UI)

Install:
    pip install streamlit

Also create .streamlit/config.toml (see the theme settings I gave you) and run:
    streamlit run app.py
"""

import tempfile
from pathlib import Path

import streamlit as st

st.set_page_config(page_title="Job Application Helper", page_icon="📄", layout="wide")

# ----------------------------------------------------------------------
# DESIGN: colors, fonts and sizes live here. Change the values in :root
# to re-theme the whole app.
# ----------------------------------------------------------------------
STYLE = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Bricolage+Grotesque:opsz,wght@12..96,600;12..96,800&family=DM+Sans:wght@400;500;700&display=swap');

:root {
  --ink: #1D1B4C;
  --violet: #4B3FE0;
  --violet-dark: #3A2FC4;
  --mist: #F4F3FF;
  --field: #F8F7FF;
  --line: #DAD8F5;
  --text: #25244A;
  --muted: #5E5C80;
  --amber: #FFB703;
}

/* Page */
.stApp { background: var(--mist); }
html, body, .stApp, .stApp p, .stApp label, .stApp li, .stApp textarea, .stApp input {
  font-family: 'DM Sans', system-ui, -apple-system, 'Segoe UI', sans-serif;
  color: var(--text);
}
.block-container { max-width: 1080px; padding-top: 2.2rem; padding-bottom: 4rem; }
[data-testid="stHeader"] { background: transparent; }
[data-testid="stToolbar"], footer { visibility: hidden; }

/* Headings */
.stApp h1, .stApp h2, .stApp h3 {
  font-family: 'Bricolage Grotesque', 'DM Sans', system-ui, sans-serif;
  color: var(--ink);
  letter-spacing: -0.015em;
}

/* Hero */
.hero { background: var(--ink); border-radius: 22px; padding: 3.2rem 3.2rem 2.8rem; margin-bottom: 1.8rem; }
.stApp .hero h1 { color: #FFFFFF; font-size: 3.1rem; line-height: 1.08; font-weight: 800; max-width: 17ch; margin: 0 0 1rem; padding: 0; }
.stApp .hero p { color: #DCDAF7; font-size: 1.2rem; line-height: 1.55; max-width: 52ch; margin: 0; }
.hero .points { display: flex; flex-wrap: wrap; gap: 0.6rem 1.8rem; margin-top: 1.7rem; }
.stApp .hero .points span { color: #FFFFFF; font-size: 1.02rem; font-weight: 500; }
.hero .points b { color: var(--amber); margin-right: 0.45rem; }

/* Step titles */
.step { display: flex; align-items: center; gap: 0.75rem; margin-bottom: 0.9rem; }
.step .badge { background: var(--amber); color: var(--ink); font-weight: 800; font-size: 1.05rem; width: 2.1rem; height: 2.1rem; border-radius: 50%; display: inline-flex; align-items: center; justify-content: center; }
.step .title { font-family: 'Bricolage Grotesque', 'DM Sans', sans-serif; font-weight: 800; font-size: 1.55rem; color: var(--ink); }

/* Panels (st.container with border) */
[data-testid="stVerticalBlockBorderWrapper"] { background: #FFFFFF; border: 1px solid var(--line); border-radius: 16px; padding: 0.6rem 0.8rem; }

/* Inputs */
[data-testid="stWidgetLabel"] p { font-size: 1rem; font-weight: 700; color: var(--text); }
[data-testid="stFileUploaderDropzone"] { background: var(--field); border: 2px dashed #B9B4F0; border-radius: 12px; }
.stTextArea textarea, .stTextInput input { background: var(--field); border: 1px solid var(--line); border-radius: 10px; font-size: 1.02rem; color: var(--text); }
.stRadio label p { font-size: 1.02rem; font-weight: 500; }

/* Buttons */
.stButton > button { background: var(--violet); border: 0; border-radius: 12px; min-height: 3.3rem; padding: 0.7rem 2.2rem; }
.stButton > button p { color: #FFFFFF; font-size: 1.12rem; font-weight: 700; }
.stButton > button:hover { background: var(--violet-dark); }
.stDownloadButton > button { background: #FFFFFF; border: 2px solid var(--violet); border-radius: 12px; min-height: 2.9rem; }
.stDownloadButton > button p { color: var(--violet); font-weight: 700; font-size: 1rem; }
.stDownloadButton > button:hover { background: var(--field); }

/* Notes */
.note { color: var(--muted); font-size: 1rem; line-height: 1.5; margin: 0.35rem 0 0; }

/* Results */
.results-head { margin: 2.2rem 0 0.2rem; }
.stApp .results-head h2 { font-size: 2.1rem; font-weight: 800; margin: 0; padding: 0; }
button[data-baseweb="tab"] p { font-size: 1.08rem; font-weight: 700; }
[data-baseweb="tab-panel"] p, [data-baseweb="tab-panel"] li { font-size: 1.05rem; line-height: 1.65; max-width: 75ch; }

@media (max-width: 700px) {
  .hero { padding: 2rem 1.4rem; }
  .stApp .hero h1 { font-size: 2.1rem; }
}
</style>
"""
st.markdown(STYLE, unsafe_allow_html=True)

# Reuse the Gemini client, retry logic and tools from job_agent.py
try:
    from google.genai import types

    from job_agent import fetch_job_posting, generate, read_file
except Exception as error:
    st.error(
        "Could not start. Make sure GEMINI_API_KEY is set in this terminal "
        f"and job_agent.py is in the same folder.\n\nDetails: {error}"
    )
    st.stop()

RULES = """
STRICT RULES:
- Use ONLY facts that appear in the candidate's resume. Never invent
  skills, jobs, degrees, numbers, or achievements.
- You may reorder, reword, and emphasize existing content.
- If the job needs something the resume lacks, do NOT claim it.
- Never open a cover letter with cliches like "I am writing to express my
  interest". Start with something specific from the candidate's experience.
- Keep the tone professional and specific, not generic.
"""


def ask(system: str, prompt: str) -> str:
    config = types.GenerateContentConfig(system_instruction=system)
    return generate(prompt, config).text


def read_uploaded_resume(uploaded) -> str:
    """Save the upload to a temporary file so read_file() can parse it."""
    suffix = Path(uploaded.name).suffix
    with tempfile.NamedTemporaryFile(delete=False, suffix=suffix) as tmp:
        tmp.write(uploaded.getvalue())
        temp_path = tmp.name
    text = read_file(temp_path)
    Path(temp_path).unlink(missing_ok=True)
    return text


def generate_documents(resume: str, job: str, status) -> dict:
    status.write("Comparing your resume with the job...")
    report = ask(
        "You are an honest career coach." + RULES,
        f"List (1) strong matches, (2) missing skills, (3) what to emphasize.\n\n"
        f"JOB:\n{job}\n\nRESUME:\n{resume}",
    )

    status.write("Tailoring your resume...")
    new_resume = ask(
        "You are an expert resume writer." + RULES,
        f"Tailor this resume for the job. Output clean Markdown only.\n\n"
        f"JOB:\n{job}\n\nRESUME:\n{resume}",
    )

    status.write("Writing the first draft of your cover letter...")
    draft = ask(
        "You are an expert cover letter writer." + RULES,
        f"Write a cover letter of 250-350 words for this job.\n\n"
        f"JOB:\n{job}\n\nRESUME:\n{resume}",
    )

    status.write("Editing the cover letter against your resume...")
    final_letter = ask(
        "You are a strict editor." + RULES,
        "Review this cover letter against the rules and the resume. Fix anything "
        "generic, cliched, too long, or not supported by the resume. Return ONLY "
        f"the improved final letter.\n\nLETTER:\n{draft}\n\nRESUME:\n{resume}\n\nJOB:\n{job}",
    )
    return {"report": report, "resume": new_resume, "letter": final_letter}


# ----------------------------- Interface -----------------------------
st.markdown(
    """
<div class="hero">
<h1>Match your resume to the job you want</h1>
<p>Upload your resume, add a job, and get a tailored resume, a cover letter and an honest list of skill gaps.</p>
<div class="points">
<span><b>✓</b>Uses only facts from your resume</span>
<span><b>✓</b>Shows what you are missing</span>
<span><b>✓</b>You review everything before sending</span>
</div>
</div>
""",
    unsafe_allow_html=True,
)

left, right = st.columns(2, gap="large")

with left:
    with st.container(border=True):
        st.markdown(
            '<div class="step"><span class="badge">1</span><span class="title">Add your resume</span></div>',
            unsafe_allow_html=True,
        )
        uploaded = st.file_uploader("Upload PDF, DOCX or TXT", type=["pdf", "docx", "txt"])
        st.markdown(
            '<p class="note">Scanned PDFs (photos of paper) cannot be read.</p>',
            unsafe_allow_html=True,
        )

with right:
    with st.container(border=True):
        st.markdown(
            '<div class="step"><span class="badge">2</span><span class="title">Add the job</span></div>',
            unsafe_allow_html=True,
        )
        mode = st.radio("Job source", ["Paste text", "Job link"], horizontal=True)
        if mode == "Paste text":
            job_input = st.text_area(
                "Paste the full job description", height=200,
                placeholder="Include the job title, responsibilities and requirements.",
            )
        else:
            job_input = st.text_input("Job posting link")
            st.markdown(
                '<p class="note">Some sites, such as LinkedIn, block links. If it fails, paste the text instead.</p>',
                unsafe_allow_html=True,
            )

st.markdown(
    '<div class="step" style="margin-top:1.6rem"><span class="badge">3</span><span class="title">Create your application</span></div>',
    unsafe_allow_html=True,
)
button_col, note_col = st.columns([1, 2], gap="medium")
with button_col:
    create = st.button("Create my application", type="primary")
with note_col:
    st.markdown(
        '<p class="note">Takes about a minute. Your text is sent to Google Gemini to write the results.</p>',
        unsafe_allow_html=True,
    )

if create:
    if not uploaded or not job_input.strip():
        st.warning("Add your resume and a job first.")
        st.stop()

    resume_text = read_uploaded_resume(uploaded)
    if resume_text.startswith("ERROR") or len(resume_text.strip()) < 100:
        st.error(
            "Could not read enough text from the resume. Upload a text-based PDF, "
            f"DOCX or TXT file. {resume_text[:150]}"
        )
        st.stop()

    job_text = job_input.strip()
    if mode == "Job link":
        job_text = fetch_job_posting(job_text)
        if job_text.startswith("ERROR"):
            st.error(job_text)
            st.stop()

    try:
        with st.status("Creating your application...", expanded=True) as status:
            st.session_state["results"] = generate_documents(resume_text, job_text, status)
            status.update(label="Your application is ready", state="complete", expanded=False)
    except Exception as error:
        st.error(f"Something went wrong: {error}")

results = st.session_state.get("results")
if results:
    st.markdown(
        '<div class="results-head"><h2>Your application</h2>'
        '<p class="note">Read every line before you send it. Fix anything that does not sound like you.</p></div>',
        unsafe_allow_html=True,
    )
    with st.container(border=True):
        tab1, tab2, tab3 = st.tabs(["Match report", "Tailored resume", "Cover letter"])
        with tab1:
            st.markdown(results["report"])
        with tab2:
            st.markdown(results["resume"])
            st.download_button("Download resume (.md)", results["resume"], "tailored_resume.md")
        with tab3:
            st.markdown(results["letter"])
            st.download_button("Download cover letter (.md)", results["letter"], "cover_letter.md")