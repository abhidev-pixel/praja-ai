# PRAJA AI — Indian Citizen Legal Assistance Platform

**Know Your Rights. Understand Your Law.**

Praja AI is an educational Indian citizen legal information and awareness assistant built with **FastAPI**, **ChromaDB**, **Sentence Transformers** (`all-MiniLM-L6-v2`), **Google Gemini**, and **Next.js** (React + TypeScript + Tailwind CSS).

> [!IMPORTANT]
> Praja AI is an educational legal information assistant, **not** a lawyer, police officer, or government authority. It does not provide legal advice. For emergencies in India, call **112** (Emergency) or **100** (Police).

---

## Project Structure

- `legal_documents/` — Original central and Kerala state law PDFs (preserved untouched)
- `extracted_text/` — Extracted page-marked text files
- `scripts/` — PDF extraction, chunking, and cleaning scripts
- `chunks/` — Cleaned JSONL datasets (initial dataset: `kerala_police_act_chunks_cleaned.jsonl`, 131 sections)
- `backend/` — FastAPI server, RAG pipeline, persistent ChromaDB store, ingestion CLI, and `pytest` suite
- `frontend/` — Next.js App Router frontend

---

## Local Development Setup

### 1. Configure Environment Variables

Copy `.env.example` to `.env` in the project root and set your Gemini API key:

```env
GEMINI_API_KEY=your_real_gemini_api_key
```

Copy `frontend/.env.example` to `frontend/.env.local` (defaults to `http://localhost:8000`).

### 2. Ingest Legal Chunks into ChromaDB

From the project root (using the `.venv` Python environment):

```powershell
.\.venv\Scripts\python.exe backend\scripts\ingest_chunks.py
```

To ingest future cleaned JSONL datasets without duplicates:

```powershell
.\.venv\Scripts\python.exe backend\scripts\ingest_chunks.py --file chunks\another_act_cleaned.jsonl
```

### 3. Run the Backend API

```powershell
cd backend
..\.venv\Scripts\uvicorn.exe app.main:app --reload --port 8000
```

Endpoints:
- `GET /health`
- `POST /api/chat`
- `POST /api/feedback`
- `GET /api/sources`

### 4. Run the Frontend

```powershell
cd frontend
npm.cmd run dev
```

Open `http://localhost:3000` in your browser.

### 5. Run Tests

```powershell
cd backend
..\.venv\Scripts\pytest.exe -v
```

---

## Free Public URL Deployment (GitHub + Hugging Face Spaces + Vercel, \$0)

If you want a permanent public link to share on LinkedIn for \$0:

### Step 1: Push Your Code to GitHub
Make sure `.env` is **not** committed (`.gitignore` already excludes `.env`, `.venv/`, `backend/chroma_db/`, and `frontend/node_modules/`).

```powershell
git init
git add .
git commit -m "Initial Praja AI MVP"
git branch -M main
git remote add origin https://github.com/<your-username>/praja-ai.git
git push -u origin main
```

### Step 2: Deploy the Backend on Hugging Face Spaces (Free 16 GB RAM)
1. Go to [huggingface.co/spaces](https://huggingface.co/spaces) → **Create new Space**.
2. Choose **Docker** as the Space SDK, **Blank** template, and **CPU basic (16 GB RAM — Free)**.
3. Push this repository to the Space's Git remote (it uses the root `Dockerfile` on port `7860` and auto-ingests `chunks/kerala_police_act_chunks_cleaned.jsonl` on startup).
4. In the Space's **Settings → Variables and secrets**, add:
   - **Secret:** `GEMINI_API_KEY` = your Gemini API key
   - **Variable:** `ALLOWED_ORIGINS` = `https://<your-vercel-app>.vercel.app` (you can update this after Step 3)
5. Copy your Space's direct URL (e.g., `https://<your-username>-praja-ai.hf.space`).

### Step 3: Deploy the Frontend on Vercel (Free)
1. Go to [vercel.com](https://vercel.com) → **Add New Project** → import your GitHub repository.
2. Set **Root Directory** to `frontend`.
3. Add the environment variable:
   - `NEXT_PUBLIC_API_URL` = `https://<your-username>-praja-ai.hf.space`
4. Click **Deploy** — Vercel will give you your public URL (e.g., `https://praja-ai.vercel.app`) to share on LinkedIn!
5. Go back to Hugging Face Space Settings and set `ALLOWED_ORIGINS` to your exact Vercel URL.

---

## Alternative Backend: Render (Paid Disk Recommended)

### Backend on Render

1. Push this repository to GitHub (`.env`, `backend/chroma_db/`, `node_modules/`, and `.venv/` are excluded by `.gitignore`).
2. Create a new **Web Service** on Render (or use `render.yaml`) with:
   - **Root Directory**: `backend`
   - **Build Command**: `pip install -r requirements.txt`
   - **Start Command**: `uvicorn app.main:app --host 0.0.0.0 --port $PORT`
3. Set environment variables in Render:
   - `GEMINI_API_KEY`: your Gemini API key
   - `ALLOWED_ORIGINS`: your Vercel frontend URL (e.g., `https://praja-ai.vercel.app`)
   - `APP_ENV`: `production`
   - `CHROMA_DB_PATH`: `/var/data/chroma_db` (when using a Render Persistent Disk)
4. **Important — Ephemeral Filesystem Limitation**:
   - On Render's free tier (without a persistent disk), the container filesystem is **ephemeral**: any files written at runtime (including `chroma_db/`) are wiped on every deploy or container restart.
   - To keep ChromaDB persistent, either attach a **Render Persistent Disk** mounted at `/var/data` and run `python scripts/ingest_chunks.py` once via Render Shell, or run ingestion during startup if the collection is empty.

### Frontend on Vercel

1. Import the GitHub repo in **Vercel** and set the **Root Directory** to `frontend`.
2. Add the environment variable:
   - `NEXT_PUBLIC_API_URL`: your Render backend URL (e.g., `https://praja-ai-backend.onrender.com`)
3. Deploy.
