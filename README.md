# Fixora – AI-Powered GitHub Issue Resolution Agent

An autonomous multi-agent system built with **FastAPI**, **LangGraph**, **LlamaIndex + ChromaDB (RAG)**, and a **React + Vite** dashboard. Give Fixora a GitHub issue and it indexes the codebase, locates the bug, generates a patch, scores it, and opens a Pull Request.

## Live Production URLs

- **Frontend (Vercel)**: https://frontend-blush-mu-73.vercel.app
- **Backend API (Railway)**: https://fixora-api-production.up.railway.app (opens a status message, `{"service": "Fixora", "status": "running"}`, because this is an API with no web page)
- **Backend Health Check**: https://fixora-api-production.up.railway.app/health (`{"status": "ok"}`)
- **Swagger API Documentation**: https://fixora-api-production.up.railway.app/docs
- **GitHub Repository**: https://github.com/codeM2-hub/Fixora

## How It Works

Fixora runs a 5-step pipeline, with one specialised agent per step, wired together as a LangGraph state graph. If any agent reports an error, the pipeline stops early instead of producing a bad patch.

![Fixora landing page (light theme)](Ai-ain-t-Ready-for-us-/assets/landing.png)
![Fixora landing page (dark theme)](Ai-ain-t-Ready-for-us-/assets/landing_dark.png)

### 1. Indexer Agent
Clones the repository and splits the code into chunks, which are embedded and stored in ChromaDB. Time Machine mode (on by default) finds the parent commit of the commit that closed the issue, so Fixora indexes the code as it was **before** the fix.

### 2. Issue Processor Agent
![Issue Processor Agent](Ai-ain-t-Ready-for-us-/assets/issue_processor.png)

Reads the issue and classifies it by type, component and severity, and extracts reproduction steps.

### 3. Localizer Agent
![Localizer Agent](Ai-ain-t-Ready-for-us-/assets/localizer.png)

Runs a semantic search over the vector index to find the files and code snippets most likely to contain the bug.

### 4. Patcher Agent
![Patcher Agent](Ai-ain-t-Ready-for-us-/assets/patcher.png)

Gives the localised context to the LLM to produce a minimal patch diff.

### 5. Evaluator Agent
![Evaluator Agent](Ai-ain-t-Ready-for-us-/assets/evaluator_main.png)
![Evaluator Agent workflow](Ai-ain-t-Ready-for-us-/assets/evaluator.jpg)

Scores the patch on four rubric dimensions, produces an overall confidence score, and opens a Pull Request on GitHub.

![Generated GitHub Pull Request](Ai-ain-t-Ready-for-us-/assets/github_pr.jpg)

## System Architecture

- **Frontend (`Ai-ain-t-Ready-for-us-/frontend/`)**: React 18, Vite, React Router, Tailwind CSS, Framer Motion, Axios. One page per agent (Indexer, Issue Processor, Localizer, Patcher, Evaluator).
- **Backend (`Ai-ain-t-Ready-for-us-/app/`)**: Python 3.11, FastAPI, LangGraph for orchestration, Pydantic settings.
- **LLM**: Groq by default (free tier), with OpenAI and DeepSeek supported through an OpenAI-compatible client. Switch with `LLM_PROVIDER`.
- **RAG**: LlamaIndex chunking, local HuggingFace embeddings (`BAAI/bge-small-en-v1.5`, no API key needed) and ChromaDB for vector search.
- **GitHub integration**: PyGithub and GitPython for issues, commits and Pull Requests, plus a signed webhook receiver.
- **Deployment**: Frontend on Vercel, backend on Railway (Docker). The frontend calls `/api/...`, and a Vercel rewrite forwards those calls to the Railway backend.

## Quick Start (Docker Compose)

```bash
git clone https://github.com/codeM2-hub/Fixora.git
cd Fixora/Ai-ain-t-Ready-for-us-
cp .env.example .env
# edit .env and add your keys
docker compose up --build
```

- **Backend API**: http://localhost:8000
- **Swagger Docs**: http://localhost:8000/docs

## Local Setup

You need Python 3.10+, Node.js 18+ and Git. A free [Groq](https://console.groq.com) key is enough to run everything.

### 1. Backend
```bash
cd Ai-ain-t-Ready-for-us-
python -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env            # Windows: copy .env.example .env
APP_PORT=8002 python -m app.main
```

The dev frontend proxies `/api` to port **8002**, so run the backend there (or change the proxy target in `frontend/vite.config.js`).

### 2. Frontend
```bash
cd Ai-ain-t-Ready-for-us-/frontend
npm install
npm run dev
```

Open http://localhost:3000.

### 3. Run the tests
```bash
cd Ai-ain-t-Ready-for-us-
pytest tests/ -v
```

## Environment Variables

| Variable | Description |
| :--- | :--- |
| `GROQ_API_KEY` | Groq API key (default provider) |
| `OPENAI_API_KEY` | OpenAI API key (if `LLM_PROVIDER=openai`) |
| `DEEPSEEK_API_KEY` | DeepSeek API key (if `LLM_PROVIDER=deepseek`) |
| `LLM_PROVIDER` | `groq`, `openai` or `deepseek` |
| `LLM_MODEL` | Model name for the chosen provider |
| `EMBEDDING_MODEL` | Local embedding model (default `BAAI/bge-small-en-v1.5`) |
| `GITHUB_TOKEN` | GitHub personal access token with `repo` scope |
| `GITHUB_WEBHOOK_SECRET` | Secret used to verify GitHub webhook signatures |
| `APP_PORT` | Port the API listens on (default `8000`) |
| `LOG_LEVEL` | Logging level (default `INFO`) |

Never commit your `.env` file. Keys belong in your hosting dashboard (Railway or Vercel) or a local `.env`.

## API Endpoints

| Method | Path | Description |
| :--- | :--- | :--- |
| GET | `/health` | Health check |
| POST | `/api/index` | Run the full 5-agent pipeline for a repo and issue |
| GET | `/api/issue` | Result of the Issue Processor agent |
| GET | `/api/localize` | Result of the Localizer agent |
| GET | `/api/patch` | Result of the Patcher agent |
| GET | `/api/evaluate` | Result of the Evaluator agent |
| POST | `/webhook/github` | GitHub webhook receiver (verifies signature) |
| POST | `/webhook/trigger` | Manual pipeline trigger for testing |

The `GET` endpoints return the cached result of the latest run, so call `POST /api/index` first.

### Manual Trigger Example

```bash
curl -X POST http://localhost:8000/webhook/trigger \
  -H "Content-Type: application/json" \
  -d '{
    "repo_url": "https://github.com/owner/repo.git",
    "issue_number": 42,
    "issue_title": "add() returns wrong result",
    "issue_body": "The add function subtracts instead of adding."
  }'
```

## GitHub Webhook Setup

1. In the target repository, go to **Settings → Webhooks → Add webhook**.
2. Payload URL: `https://fixora-api-production.up.railway.app/webhook/github`
3. Content type: `application/json`
4. Secret: the value of `GITHUB_WEBHOOK_SECRET`
5. Events: select **Issues**. Fixora handles `opened` and `reopened` issues.

## Known Limitations

- The vector index is stored on local disk, and the latest pipeline result is kept in memory. On Railway this means both reset whenever the service redeploys or restarts, so re-run the pipeline afterwards.
- A run is a single long request. It can take a while on large repositories, and only one run result is kept at a time.
- The backend loads a local embedding model, so it needs roughly 1–2 GB of RAM. Very small hosting plans may run out of memory.
- Patches are AI-generated. Always review the Pull Request before merging.

## Production Deployment Guide (Railway + Vercel)

1. **Backend (Railway)**:
   - Create a new Railway project and a service from this GitHub repository.
   - Set **Root Directory** to `Ai-ain-t-Ready-for-us-`. Railway builds the included `Dockerfile`.
   - Set the health check path to `/health` and expose port `8000`.
   - Add the environment variables from the table above in the service's **Variables** tab.
2. **Frontend (Vercel)**:
   - Import the repository in Vercel and set **Root Directory** to `Ai-ain-t-Ready-for-us-/frontend`. The framework is detected as Vite.
   - In the project's **Routing** settings, add a rewrite from `/api/(.*)` to `https://<your-railway-domain>/api/$1`, so the frontend's `/api` calls reach the backend.
3. **Redeploys**: both services redeploy automatically on every push to `main`.

## Project Structure

```
Fixora/
├── Ai-ain-t-Ready-for-us-/
│   ├── app/
│   │   ├── agents/                # 5 LangGraph nodes, one per phase
│   │   │   ├── indexer.py             # Repo cloning + Chroma indexing
│   │   │   ├── issue_processor.py     # Issue classification
│   │   │   ├── localizer.py           # RAG retrieval
│   │   │   ├── patcher.py             # Patch generation
│   │   │   └── evaluator.py           # Scoring + PR creation
│   │   ├── tools/                 # Reusable utilities
│   │   │   ├── repo_utils.py          # Git clone + file listing
│   │   │   ├── chunker.py             # LlamaIndex code chunker
│   │   │   ├── vector_store.py        # Chroma read/write
│   │   │   ├── llm_client.py          # Groq / OpenAI / DeepSeek wrapper
│   │   │   ├── github_client.py       # PyGithub wrapper
│   │   │   └── code_applicator.py     # Patch + commit utilities
│   │   ├── api.py                 # /api routes used by the frontend
│   │   ├── webhook.py             # GitHub webhook router
│   │   ├── graph.py               # LangGraph wiring
│   │   ├── state.py               # Shared pipeline state
│   │   ├── config.py              # Pydantic settings
│   │   └── main.py                # FastAPI app
│   ├── frontend/                  # React + Vite dashboard
│   ├── tests/                     # Integration tests
│   ├── assets/                    # README screenshots
│   ├── Dockerfile
│   ├── docker-compose.yml
│   ├── requirements.txt
│   └── .env.example
└── lab/                           # Sample code used for testing
```

## Documentation

More detail lives in the project folder: `HOW_TO_RUN.md`, `CORE_WORKFLOW.md`, `AGENTS_EXPLAINED.md`, `CODE_WALKTHROUGH.md`, `TESTING_GUIDE.md` and `FREE_API_KEYS_GUIDE.md`.
