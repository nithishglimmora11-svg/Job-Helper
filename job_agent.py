"""
Job Application Agent - Gemini tool-calling version

Install:
    pip install google-genai requests beautifulsoup4 pypdf python-docx

Run (job can be a URL or a file path):
    python job_agent.py job.txt resume.txt
    python job_agent.py https://example.com/jobs/123 resume.pdf

The agent decides which tools to call. You approve every file it saves.
"""

import sys
import time
from pathlib import Path

import requests
from bs4 import BeautifulSoup
from google import genai
from google.genai import types

client = genai.Client()  # reads GEMINI_API_KEY from the environment
MODEL = "gemini-3.6-flash"  # use the model name shown in Google AI Studio
MAX_STEPS = 12  # guardrail: the agent can never loop forever
OUTPUT_DIR = Path("output")


# ----------------------------------------------------------------------
# TOOLS: normal Python functions. Gemini reads the name, the type hints
# and the docstring to understand when and how to use each one.
# ----------------------------------------------------------------------
def fetch_job_posting(url: str) -> str:
    """Download a job posting web page and return its visible text.

    Args:
        url: The full web address of the job posting.
    """
    try:
        headers = {"User-Agent": "Mozilla/5.0 (job-helper learning project)"}
        page = requests.get(url, headers=headers, timeout=20)
        page.raise_for_status()
        soup = BeautifulSoup(page.text, "html.parser")
        for tag in soup(["script", "style", "nav", "footer", "header"]):
            tag.decompose()
        text = " ".join(soup.get_text(separator=" ").split())
        if len(text) < 300:
            return "ERROR: Page had almost no text (it may need login or JavaScript). Ask the user to paste the job text into a file."
        return text[:15000]
    except Exception as error:
        return f"ERROR: Could not fetch the page: {error}"


def read_file(path: str) -> str:
    """Read a local .txt, .md, .pdf or .docx file and return its text.

    Args:
        path: Path to the file, for example resume.pdf
    """
    try:
        file = Path(path)
        if not file.exists():
            return f"ERROR: File not found: {path}"
        suffix = file.suffix.lower()
        if suffix == ".pdf":
            from pypdf import PdfReader

            pages = PdfReader(str(file)).pages
            return "\n".join(page.extract_text() or "" for page in pages)
        if suffix == ".docx":
            from docx import Document

            return "\n".join(p.text for p in Document(str(file)).paragraphs)
        return file.read_text(encoding="utf-8")
    except Exception as error:
        return f"ERROR: Could not read file: {error}"


def save_file(filename: str, content: str) -> str:
    """Save text content to a file in the output folder (needs user approval).

    Args:
        filename: Name of the file, for example cover_letter.md
        content: The full text to write into the file.
    """
    safe_name = Path(filename).name  # blocks paths like ../../something
    print(f"\n--- The agent wants to save '{safe_name}' ({len(content)} characters) ---")
    print(content[:500] + ("\n... (truncated preview)" if len(content) > 500 else ""))
    answer = input(f"Save {safe_name}? (y/n): ").strip().lower()
    if answer != "y":
        return "The user REJECTED saving this file. Ask what to change."
    OUTPUT_DIR.mkdir(exist_ok=True)
    (OUTPUT_DIR / safe_name).write_text(content, encoding="utf-8")
    return f"Saved to {OUTPUT_DIR / safe_name}"


TOOLS = {
    "fetch_job_posting": fetch_job_posting,
    "read_file": read_file,
    "save_file": save_file,
}

SYSTEM_PROMPT = """You are a job application assistant that uses tools.

WORKFLOW:
1. Read the candidate's resume (use read_file).
2. Get the job description (fetch_job_posting for a URL, read_file for a file).
3. Write a tailored resume in Markdown and a cover letter (250-350 words).
4. SELF-REVIEW: check your cover letter against the rules below. If it is
   generic, too long, or claims anything not in the resume, rewrite it ONCE.
5. Save both with save_file as tailored_resume.md and cover_letter.md.
6. Finish with a short summary: strengths, gaps, and anything to double-check.

STRICT RULES:
- Use ONLY facts that appear in the resume. Never invent skills, jobs,
  degrees, numbers, or achievements.
- If the job needs something the resume lacks, do NOT claim it. Mention it
  as a gap in your final summary instead.
- If a tool returns an ERROR, tell the user what to do. Do not guess.
- Never open the cover letter with clichés like "I am writing to express my
  interest". Start with something specific from the candidate's experience.
"""


def generate(contents, config):
    """Call Gemini. Retry temporary errors, but stop at once on 404."""
    for attempt in range(3):
        try:
            return client.models.generate_content(
                model=MODEL, contents=contents, config=config
            )
        except Exception as error:
            if "404" in str(error) or attempt == 2:
                raise  # a wrong model name will never fix itself
            print(f"    Temporary error ({error}). Retrying in 20 seconds...")
            time.sleep(20)


def run_agent(job: str, resume_path: str) -> None:
    config = types.GenerateContentConfig(
        system_instruction=SYSTEM_PROMPT,
        tools=list(TOOLS.values()),
        # We run the tools ourselves so you can SEE the agent loop.
        automatic_function_calling=types.AutomaticFunctionCallingConfig(disable=True),
    )

    task = (
        f"Create a tailored resume and cover letter.\n"
        f"Resume file: {resume_path}\n"
        f"Job description source: {job}"
    )
    contents = [types.Content(role="user", parts=[types.Part(text=task)])]

    for step in range(1, MAX_STEPS + 1):
        response = generate(contents, config)
        contents.append(response.candidates[0].content)  # keep the model's turn

        calls = response.function_calls
        if not calls:  # no tool requested: the agent is finished
            print("\n=== AGENT FINISHED ===")
            print(response.text)
            return

        result_parts = []
        for call in calls:
            args = dict(call.args)
            print(f"[step {step}] Agent calls: {call.name}({', '.join(args)})")
            result = TOOLS[call.name](**args)
            result_parts.append(
                types.Part.from_function_response(
                    name=call.name, response={"result": result}
                )
            )
        contents.append(types.Content(role="user", parts=result_parts))

    print(f"Stopped: reached the {MAX_STEPS}-step limit.")


if __name__ == "__main__":
    if len(sys.argv) < 3:
        print("Usage: python job_agent.py <job url or file> <resume file>")
        sys.exit(1)
    run_agent(job=sys.argv[1], resume_path=sys.argv[2])