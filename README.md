# Job Application Helper

A Python tool that takes your resume and a job description, then uses the Google Gemini API to:

1. Extract the key requirements from the job posting
2. Show an honest match report (strengths and gaps)
3. Rewrite your resume to highlight relevant experience
4. Write a tailored cover letter

The prompts include strict rules so the model **never invents skills or experience** that are not in your original resume.

## Tech stack

- Python 3.10+
- Google Gemini API (`google-genai`)

## Setup

```bash
git clone https://github.com/YOUR-USERNAME/job-helper.git
cd job-helper
python -m venv venv
venv\Scripts\activate        # Windows
# source venv/bin/activate   # Mac/Linux
pip install -r requirements.txt
```

Get a free API key from [Google AI Studio](https://aistudio.google.com) and set it in your terminal:

```bash
# Windows PowerShell
$env:GEMINI_API_KEY="your-key"

# Mac/Linux
export GEMINI_API_KEY="your-key"
```

## Usage

1. Copy `sample_resume.txt` to `resume.txt` and replace it with your own resume (plain text)
2. Copy `sample_job.txt` to `job.txt` and replace it with a real job description
3. Run:

```bash
python job_helper_gemini.py
```

Output files:

- `tailored_resume.md`
- `cover_letter.md`

Always read and edit the results before sending them to an employer.

## How it works

The script is a simple four-step pipeline. Each step is a separate function with its own prompt, and all model calls go through one `ask()` function, so switching to another LLM provider only means changing that function.

| Step | Function | Purpose |
|------|----------|---------|
| 1 | `analyze_job()` | Extracts structured JSON from the job description |
| 2 | `match_report()` | Compares resume and job, lists gaps |
| 3 | `tailor_resume()` | Rewrites the resume using only real facts |
| 4 | `write_cover_letter()` | Writes a specific, non-generic letter |

## Privacy

Your real resume and generated files are listed in `.gitignore` and are not uploaded to GitHub. Never commit your API key.

## Limitations

- Works with plain text input only (no PDF or DOCX yet)
- Output quality depends on the model, so always review it manually
- The free API tier has rate limits

## Roadmap

- [ ] Fetch job postings from a URL
- [ ] Read PDF and DOCX resumes
- [ ] Self-review loop: the model critiques and improves its own cover letter
- [ ] Turn the pipeline into a tool-calling agent
- [ ] Simple Streamlit interface

## What I learned

(Write 3 to 5 sentences here: what went wrong, such as retired model names, how you fixed it, and what you would improve next.)