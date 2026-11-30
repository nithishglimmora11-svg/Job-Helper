"""
Job Application Helper - Gemini version

Setup:
    pip install google-genai
    Set your key in the terminal (do NOT paste it in this file):
        Windows PowerShell:  $env:GEMINI_API_KEY="your-key"
        Mac/Linux:           export GEMINI_API_KEY="your-key"

Usage:
    1. Put your resume as plain text in resume.txt
    2. Put the job description in job.txt
    3. Run: python job_helper_gemini.py
    Output: tailored_resume.md and cover_letter.md
"""

import json
import time
from pathlib import Path

from google import genai

client = genai.Client()  # reads GEMINI_API_KEY automatically
MODEL = "gemini-3.6-flash" # check Google AI Studio for the newest Flash model

RULES = """
STRICT RULES:
- Use ONLY facts that appear in the candidate's resume. Never invent
  skills, jobs, degrees, numbers, or achievements.
- You may reorder, reword, and emphasize existing content.
- If the job needs something the resume lacks, do NOT claim it.
- Keep the tone professional and specific, not generic.
"""


def ask(system: str, user: str, max_tokens: int = 8000, as_json: bool = False) -> str:
    """Send one request to Gemini and return the text reply.
    Retries a few times, because the free tier can hit rate limits."""
    config = {"system_instruction": system, "max_output_tokens": max_tokens}
    if as_json:
        config["response_mime_type"] = "application/json"

    for attempt in range(3):
        try:
            response = client.models.generate_content(
                model=MODEL, contents=user, config=config
            )
            return response.text
        except Exception as error:
            print(f"    Request failed ({error}). Retrying in 20 seconds...")
            time.sleep(20)
    raise RuntimeError("Gemini request failed 3 times. Check your key and limits.")


def analyze_job(job_text: str) -> dict:
    """Step 1: extract structured info from the job description."""
    system = "You extract structured data from job descriptions. Reply with JSON only."
    user = f"""Extract from this job description:
{{
  "job_title": "",
  "company": "",
  "required_skills": [],
  "nice_to_have": [],
  "key_responsibilities": [],
  "keywords": []
}}

JOB DESCRIPTION:
{job_text}"""
    raw = ask(system, user, as_json=True)
    raw = raw.replace("```json", "").replace("```", "").strip()
    return json.loads(raw)


def match_report(resume: str, job_info: dict) -> str:
    """Step 2: compare resume to job and show gaps (honest feedback)."""
    system = "You are a career coach. Be honest and concise." + RULES
    user = f"""Compare the resume with the job requirements.
List: (1) strong matches, (2) missing skills, (3) what to emphasize.

JOB INFO:
{json.dumps(job_info, indent=2)}

RESUME:
{resume}"""
    return ask(system, user)


def tailor_resume(resume: str, job_info: dict) -> str:
    """Step 3: rewrite the resume for this job."""
    system = "You are an expert resume writer." + RULES
    user = f"""Tailor this resume for the job. Output clean Markdown only.
Put the most relevant experience first and naturally include
relevant keywords the candidate truly has.

JOB INFO:
{json.dumps(job_info, indent=2)}

ORIGINAL RESUME:
{resume}"""
    return ask(system, user)


def write_cover_letter(resume: str, job_info: dict) -> str:
    """Step 4: write a cover letter."""
    system = "You are an expert cover letter writer." + RULES
    user = f"""Write a cover letter (250-350 words) for this job.
Structure: strong opening, 2 paragraphs linking real experience to
the role's needs, short closing. Do not use cliches like
"I am writing to express my interest".

JOB INFO:
{json.dumps(job_info, indent=2)}

RESUME:
{resume}"""
    return ask(system, user)


def main():
    resume = Path("resume.txt").read_text(encoding="utf-8")
    job_text = Path("job.txt").read_text(encoding="utf-8")

    print("1/4 Analyzing job description...")
    job_info = analyze_job(job_text)
    print(f"    Role: {job_info.get('job_title')} at {job_info.get('company')}")

    print("2/4 Checking how well you match...")
    print("\n" + match_report(resume, job_info) + "\n")

    print("3/4 Tailoring resume...")
    new_resume = tailor_resume(resume, job_info)
    Path("tailored_resume.md").write_text(new_resume, encoding="utf-8")

    print("4/4 Writing cover letter...")
    letter = write_cover_letter(resume, job_info)
    Path("cover_letter.md").write_text(letter, encoding="utf-8")

    print("\nDone! Review tailored_resume.md and cover_letter.md.")
    print("Always read and edit before sending.")


if __name__ == "__main__":
    main()