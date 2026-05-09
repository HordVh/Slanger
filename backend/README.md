# SlangIt — Backend

FastAPI server that takes plain English text and returns rewritten slang using Qwen2.5-3B-Instruct via the HuggingFace Inference API.

---

## Folder structure

```
backend/
├── app/
│   ├── main.py                  ← FastAPI app, CORS, rate limiting, startup
│   ├── routes/
│   │   └── rewrite.py           ← POST /api/rewrite  GET /api/modes
│   ├── services/
│   │   ├── llm_service.py       ← HuggingFace Inference API calls (Qwen2.5-3B)
│   │   ├── cache_service.py     ← SQLite cache (48-hour TTL)
│   │   └── safety_service.py   ← Input sanitization + output filtering
│   └── utils/
│       ├── prompt_builder.py    ← System prompts for each slang mode
│       └── text_utils.py        ← Text cleaning, chunking, skip detection
├── data/                        ← SQLite database lives here (auto-created)
├── .env.example                 ← Copy to .env and fill in your values
├── requirements.txt
├── Dockerfile
└── render.yaml                  ← One-click Render deployment config
```

---

## Step 1 — Install dependencies

Requires **Python 3.11+**.

```bash
cd backend

# Create and activate a virtual environment (recommended)
python -m venv venv

# Windows
venv\Scripts\activate

# Mac / Linux
source venv/bin/activate

pip install -r requirements.txt
```

---

## Step 2 — Configure environment

```bash
cp .env.example .env
```

Open `.env` and set your values:

```env
HF_TOKEN=hf_your_token_here
HF_MODEL_ID=Qwen/Qwen2.5-3B-Instruct
CACHE_DB_PATH=data/cache.db
```

**Getting a HuggingFace token:**
1. Create a free account at [huggingface.co](https://huggingface.co)
2. Go to [huggingface.co/settings/tokens](https://huggingface.co/settings/tokens)
3. Click **New token** → set role to **Read** → copy it into `.env`

> The free tier allows ~1,000 inference requests per day. That is plenty for development and early users.

---

## Step 3 — Run locally

```bash
mkdir -p data
uvicorn app.main:app --reload
```

The server starts at `http://localhost:8000`.

| URL | What it does |
|---|---|
| `GET /health` | Returns `{"status":"ok"}` — confirm the server is up |
| `POST /api/rewrite` | Main endpoint — rewrites text |
| `GET /api/modes` | Returns the list of available slang modes |

---

## Step 4 — Test the API

Using curl:

```bash
curl -X POST http://localhost:8000/api/rewrite \
  -H "Content-Type: application/json" \
  -d '{
    "texts": [
      "Thank you for your assistance.",
      "I do not understand what you are saying.",
      "The meeting has been rescheduled to next Wednesday."
    ],
    "mode": "genz"
  }'
```

Expected response shape:

```json
{
  "results": [
    { "original": "Thank you for your assistance.", "rewritten": "ngl appreciate it fr", "cached": false },
    { "original": "I do not understand what you are saying.", "rewritten": "bro i got no clue what ur yappin about", "cached": false },
    { "original": "The meeting has been rescheduled to next Wednesday.", "rewritten": "yo the meeting got moved to wednesday", "cached": false }
  ]
}
```

---

## API reference

### `POST /api/rewrite`

**Request body:**

```json
{
  "texts": ["string", "..."],
  "mode": "genz"
}
```

| Field | Type | Required | Description |
|---|---|---|---|
| `texts` | `string[]` | Yes | 1–50 text strings to rewrite. Max 800 chars each. |
| `mode` | `string` | No | One of: `genz`, `gamer`, `brainrot`, `nyc`, `chill`. Defaults to `genz`. |

**Response body:**

```json
{
  "results": [
    {
      "original": "string",
      "rewritten": "string",
      "cached": true
    }
  ]
}
```

If a text fails the safety check or is too short/long it is returned unchanged (`rewritten == original`).

---

## Caching

Results are cached in SQLite at `data/cache.db` for **48 hours**.

Cache key: `SHA-256(mode + ":" + original_text)` truncated to 32 hex chars.

On server startup, entries older than 48 hours are automatically deleted.

---

## Rate limiting

30 requests per minute per IP address. Exceeding this returns HTTP 429.

---

## Switching to your fine-tuned model

After completing the training steps in `training/README.md` and pushing your model to HuggingFace Hub, update `.env`:

```env
HF_MODEL_ID=your-username/slangit-qwen2.5-3b
```

Restart the server — no other changes needed.

---

## Deploying to Render (free)

Render's free tier is enough for an MVP. It sleeps after 15 minutes of inactivity — the first request after sleep takes ~30 seconds to respond while the server wakes up.

### Steps

1. Push the project to a GitHub repository
2. Go to [render.com](https://render.com) and create a free account
3. Click **New → Web Service** → connect your GitHub repo
4. Set the root directory to `backend`
5. Render will auto-detect `render.yaml` — review and confirm the settings
6. Under **Environment**, add the secret env vars:
   - `HF_TOKEN` → your HuggingFace token
7. Click **Deploy**

Once deployed, copy the URL (e.g. `https://slangit-api.onrender.com`) and update `VITE_API_URL` in the extension before rebuilding.

### Keeping the server warm (optional)

Use [cron-job.org](https://cron-job.org) (free) to ping `GET /health` every 10 minutes. This prevents the Render free tier from sleeping.

---

## Common errors

| Error | Cause | Fix |
|---|---|---|
| `401 Unauthorized` from HF | Token missing or wrong | Check `HF_TOKEN` in `.env` |
| `503 Service Unavailable` from HF | Free tier rate limit hit | Wait 60 seconds and retry |
| `ModuleNotFoundError` | venv not activated | Run `source venv/bin/activate` |
| `sqlite3.OperationalError` | `data/` folder missing | Run `mkdir -p data` |
| CORS error in extension | Extension origin not allowed | Check `ALLOWED_ORIGINS` in `.env` |
