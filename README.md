# Tantrik AI

Tantrik AI is a private-by-default, arcane-inspired Streamlit experience for learning
your resume through grounded Q&A, active-recall questions, and interview practice.

## What it does

- Accepts text-based PDF and DOCX resumes (up to 10 MB) and extracts content locally.
- Guides users through intro, upload, resume reveal, interview practice, and results.
- Offers resume-grounded chat, mock interview questions, and a downloadable practice report.
- Lets you create, select, rename, and delete separate chats from the sidebar. Chat history
  and resume data stay in the current Streamlit session.
- Extracts page-aware text, creates overlapping chunks, and builds an in-memory
  semantic index using Sentence Transformers.
- Retrieves relevant resume excerpts and recent chat turns before answering, and asks
  the configured LLM to stick to that evidence and cite it.
- Creates active-recall practice questions, then reveals answers grounded in the resume.
- Compares a pasted job description against a curated keyword list and shows terms
  missing from or mentioned only once in the resume text.
- Gives local, deterministic advice about adding verifiable outcomes and stronger
  experience bullets.
- Provides clearly labeled resume-text fallback questions without an API key. The
  interview demo score is based on word overlap with resume evidence, not an AI
  assessment or a measure of interview ability.

The app does not write uploaded resumes or embeddings to disk. The embedding model is
downloaded/cached by Sentence Transformers on first AI use. When you ask questions,
generate interview prompts, or request personalized feedback, retrieved resume excerpts
are sent to the configured LLM provider. Do not upload a resume unless you are
comfortable with that processing.

## Run locally

Use Python 3.11 for the pinned dependencies:

```powershell
py -3.11 -m venv .venv311
.\.venv311\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
Copy-Item .env.example .env
streamlit run app.py
```

For the full local Streamlit experience, including semantic search, install the local
dependencies instead:

```powershell
pip install -r requirements.txt
pip install -r requirements-local.txt
```

## Deploy to Vercel

The repository includes a Vercel-native FastAPI entry point at `api/index.py` and a
browser frontend in `public/index.html`. This avoids relying on Streamlit WebSockets,
which are not suitable for Vercel serverless functions.

Deploy from the project root:

```powershell
npm install -g vercel
vercel login
vercel
```

For a production deployment:

```powershell
vercel --prod
```

Add these environment variables in the Vercel project settings:

```text
LLM_PROVIDER=groq
LLM_MODEL=llama-3.3-70b-versatile
GROQ_API_KEY=your_groq_api_key
```

Or use OpenAI:

```text
LLM_PROVIDER=openai
LLM_MODEL=gpt-4o-mini
OPENAI_API_KEY=your_openai_api_key
```

The Vercel deployment uses a serverless-compatible lightweight retrieval path and
keyword audit. Resume text stays in the browser and is sent with chat requests. The
semantic Sentence Transformers model remains available only in the local Streamlit
version. Uploaded resumes are limited to 4 MB for Vercel request compatibility.

In the project-root `.env`, add a valid API key for the provider you choose:

```dotenv
LLM_PROVIDER=groq
LLM_MODEL=llama-3.3-70b-versatile
GROQ_API_KEY=your_groq_api_key
```

The first AI action may take longer because the configured sentence-transformer model
(`all-MiniLM-L6-v2` by default) needs to be downloaded and loaded.

## If Groq is unavailable

1. Check the [Groq API status](https://status.groq.com/), key validity, account access,
   and whether the selected model is currently available to your account.
2. Set `LLM_MODEL` in `.env` to a model available to your Groq account, then restart
   Streamlit.
3. Or switch to OpenAI by setting `LLM_PROVIDER=openai`, adding
   `OPENAI_API_KEY=your_openai_api_key`, and setting `LLM_MODEL=gpt-4o-mini`.
4. Restart Streamlit after every `.env` change. Never commit `.env` or paste a key into
   chat or source code.

Errors in the app identify the missing key, unsupported provider, or failed model
request and show the same provider-switch instructions. The local keyword check remains
available even if no LLM key is configured; Q&A and generated practice need a working
provider.

## App structure

```text
app.py                    Stage state machine and shared theme
ui/stages/intro.py        Animated rune intro
ui/stages/upload.py       PDF/DOCX parsing and progress
ui/stages/reveal.py       Resume cards, keyword audit, and chat
ui/stages/quiz.py         Resume-grounded mock interview
ui/stages/result.py       Score, retry, and report download
ui/stages/mock_data.py    Local resume adapter and fallback prompts
assets/README.md          Optional Lottie asset note
```

The intro uses CSS animations rather than a Lottie dependency. Resume adapters and
fallback prompts are isolated in `ui/stages/mock_data.py` so a structured backend can
replace them without changing the stage renderers.

## Tests

Run the focused tests with:

```powershell
python -m unittest discover -s tests -v
```
