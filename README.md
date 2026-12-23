[![CI](https://github.com/Jeetshewale/DocAssistant/actions/workflows/ci.yml/badge.svg)](https://github.com/Jeetshewale/DocAssistant/actions/workflows/ci.yml)

# DocAssist

**Ask your documents questions and get short answers where every fact cites its page.**

🌐 **Live:** https://doc-assistant-delta.vercel.app
Create a free account to try it. Your documents are private to your account. (The free server may take up to a minute to wake up.)

![DocAssist landing page](docs/screenshots/landing.png)

## What it does
- **Sign up** with a username and password. Every document is private to its owner.
- **Upload** PDF or Word files, including text inside tables. They are split into passages and embedded into Postgres with pgvector.
- **Ask** in plain language. An agent searches only the documents you are allowed to see, and uses tools such as a calculator when needed.
- **Verify.** Every answer cites `[file p.N]`, and citations are checked against the passages that were actually retrieved. If the documents do not say it, the agent says *"I couldn't find that in the documents."*

![An answer with a page citation](docs/screenshots/answer.png)

## Architecture
```mermaid
flowchart LR
    B["Browser<br/>Next.js on Vercel"] -->|JWT| API["FastAPI on Render"]
    API --> G{"Guardrails<br/>limits · injection · PII"}
    G --> L["Agent loop<br/>(hand-written)"]
    L <--> M["Gemini"]
    L --> T["Tools<br/>search · calculator · skills · MCP"]
    T --> DB[("Postgres + pgvector<br/>on Neon")]
    L --> C["Citation check"]
    C --> API
    API --> O[("Traces · feedback · memories")]
```

## Built from scratch, on purpose
The agent loop, tool registry, skills loader, guardrails, tracing and evals are written by hand, with **no agent framework**, so every step is understood and testable. A LangGraph version was built afterwards for comparison (see below).

| Area | What I built |
|---|---|
| **Agent** | manual function calling with Gemini, a max-steps limit, errors returned to the model as data |
| **RAG** | PDF/DOCX parsing with page numbers, overlapping chunks, Gemini embeddings, cosine search in pgvector |
| **Multi-backend** | Gemini or any OpenAI-compatible model (e.g. Ollama), Gemini or local embeddings, SQLite or Postgres, all behind interfaces with contract tests |
| **Extensibility** | a tool registry with auto-discovery, an MCP server and client, and skills (`SKILL.md`) with progressive disclosure |
| **Auth** | sign-up and login, argon2 passwords, short-lived JWTs, roles (admin, editor, viewer), per-document access enforced inside the SQL query, admin-only sharing |
| **Guardrails** | prompt-injection checks, untrusted-document tagging, PII masking (Presidio), citation verification, a canary token, a tool-call budget |
| **Learning** | per-step tracing, 👍/👎 feedback linked to traces, user-controlled memory, and an eval suite |
| **Production** | daily question limits, safe uploads (type by magic bytes, size, file name), CORS, health checks, CI on every push |
| **Operations** | uptime monitoring with alerts, database connections checked before use, an off switch for sign-ups |

## Security: enforced in code, not in prompts
| Threat | Defence |
|---|---|
| A user sees someone else's documents | access is filtered in the database query, not by the model |
| A poisoned document gives instructions | passages are wrapped as untrusted data; the model has no tool that writes memory |
| A made-up citation | every `[file p.N]` is checked against what search actually returned |
| Personal data reaching the model or logs | emails, phone and card numbers are masked first |
| Abuse and runaway costs | per-user daily limits checked before any model call |
| Fake or huge uploads | magic-byte type check, streamed size limit, safe file names, files deleted after ingest |
| Choosing your own role at sign-up | the role is fixed in code; a test sends `"role": "admin"` and proves it is ignored |
| A stranger pushing content to every user | only admins can share documents; everyone else gets 403 |
| Password hashes leaking into logs | SQL parameters are hidden from error messages |
| Account takeover after deactivation | the user is re-read on every request, so a disabled account is locked out at once |

## Evals: measured, not guessed
A fixed set of questions with expected facts and sources is scored for correctness, retrieval and citations.

| Run | Correct | Retrieved | Cited | Avg time |
|---|---|---|---|---|
| Agent built without its system prompt (a bug the evals found) | 0.8 | 1.0 | 0.2 | 5.3 s |
| **Fixed: same prompt as production** | **1.0** | **1.0** | **1.0** | **2.3 s** |
| `top_k = 2` instead of 4 | 1.0 | 1.0 | 1.0 | 2.3 s |

What the evals taught me: the first run exposed that the eval runner built the agent differently from the API, so one shared builder now serves the CLI, the API and the evals. When both `top_k` settings scored 100%, that showed the eval set was too easy, so multi-step questions were added.

## Testing and CI
- **187 tests** (pytest) and Ruff on every push, with Postgres + pgvector running in CI
- the front end is linted and built in CI too
- the first CI run caught two bugs that never appeared on Windows: backslash file names on Linux, and a test that depended on environment variables

## Lessons from running it for real users
Real users found bugs my tests and local setup never showed:
- **A shared demo account leaked data.** Everyone who used the demo saw each other's documents, because to the app they were one user. I replaced it with sign-up, so each person gets a private account.
- **Word tables were silently skipped.** The parser read paragraphs only, so facts inside tables never reached the database. A test document exposed it; the parser now reads the document body in order, including tables and page breaks, and a regression test keeps it fixed.
- **The serverless database closed idle connections.** Neon suspends after a few minutes of inactivity, and the next request crashed. The browser reported it as a CORS error; the server logs showed the real cause. Connections are now checked before use.
- **Password hashing was too slow for a 0.1-CPU server.** The default Argon2 settings were tuned for bigger machines. I moved to OWASP's recommended minimum, which is still secure and much faster there.

## Tech stack
Python 3.12 · uv · FastAPI · Pydantic v2 · SQLAlchemy 2 · Alembic · Postgres + pgvector · Gemini (`google-genai`) · Presidio · MCP Python SDK · PyJWT · argon2 · pytest · Ruff · GitHub Actions · Next.js · TypeScript · Tailwind CSS · Render · Vercel · Neon

## Run it locally
You need Python 3.12+, [uv](https://docs.astral.sh/uv/), Docker Desktop, Node.js LTS and a free [Gemini API key](https://aistudio.google.com/).

```bash
git clone https://github.com/Jeetshewale/DocAssistant.git
cd DocAssistant
cp .env.example .env          # then fill in your own values
docker compose up -d          # Postgres + pgvector
uv sync --all-extras
uv run alembic upgrade head
uv run python -m docassist.cli create-user admin admin
uv run fastapi dev src/docassist/api/main.py
```
In a second terminal:
```bash
cd frontend
npm install
echo NEXT_PUBLIC_API_URL=http://127.0.0.1:8000 > .env.local
npm run dev
```
Open http://localhost:3000.

Run the checks:
```bash
uv run ruff check .
uv run pytest
uv run python -m docassist.evals.run --label local --top-k 4
```

## Limitations
- The free hosting can sleep; an uptime monitor keeps it awake, but the first request after a restart can still take about a minute.
- Word files have no fixed pages, so Word citations follow manual page breaks. PDFs cite exact pages.
- Scanned PDFs (images of text) are not supported yet; there is no OCR.
- The Gemini free tier limits requests per minute and per day, so each user has a daily question limit.