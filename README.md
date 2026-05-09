# SlangIt

A Chrome extension that rewrites any webpage into casual internet slang in real time.

**Input:** "Thank you for your assistance."
**Output:** "ngl appreciate it fr"

---

## How it works

```
Chrome Extension (popup + content script)
         |
         | HTTPS POST /api/rewrite
         v
  FastAPI Backend  ──►  HuggingFace Inference API
         |                 (Qwen2.5-3B-Instruct)
         v
   SQLite Cache
```

1. User clicks the extension button on any webpage
2. The content script walks the DOM and collects text nodes
3. Text is batched and sent to the FastAPI backend
4. The backend calls Qwen2.5-3B-Instruct via HuggingFace Inference API
5. Rewritten slang text is returned and injected back into the page live

---

## Project structure

```
chromeslangprojalpha/
├── backend/        ← FastAPI API server
├── extension/      ← Chrome Extension (MV3, TypeScript, Vite, React)
├── training/       ← Dataset generation + QLoRA fine-tuning scripts
└── README.md       ← You are here
```

Each folder has its own README with step-by-step setup instructions:

| Folder | README | What it covers |
|---|---|---|
| `backend/` | [backend/README.md](backend/README.md) | Running the API locally and deploying to Render |
| `extension/` | [extension/README.md](extension/README.md) | Building and loading the extension in Chrome |
| `training/` | [training/README.md](training/README.md) | Generating a dataset and fine-tuning on Google Colab |

---

## Quickstart (5 minutes to a working demo)

### Prerequisites

- Python 3.11+
- Node.js 20+
- A free HuggingFace account + API token → [huggingface.co/settings/tokens](https://huggingface.co/settings/tokens)
- Google Chrome

### 1 — Start the backend

```bash
cd backend
cp .env.example .env
# Open .env and paste your HuggingFace token as HF_TOKEN=hf_xxx
pip install -r requirements.txt
mkdir -p data
uvicorn app.main:app --reload
```

The API is now running at `http://localhost:8000`.
Test it: open `http://localhost:8000/health` in your browser — you should see `{"status":"ok"}`.

### 2 — Build and load the extension

```bash
cd extension
npm install
npm run build
```

Then in Chrome:
1. Go to `chrome://extensions`
2. Turn on **Developer mode** (toggle, top-right)
3. Click **Load unpacked**
4. Select the `extension/dist/` folder

### 3 — Use it

- Navigate to any webpage
- Click the SlangIt icon in the Chrome toolbar
- Pick a slang mode (Gen Z, Gamer, Brainrot, NYC, Chill)
- Hit **Slangify Page**

---

## Slang modes

| Mode | Vibe | Sample slang |
|---|---|---|
| Gen Z | Default — modern internet | no cap, fr, lowkey, ngl, bussin |
| Gamer | Gaming culture | gg, ez, L, W, skill issue, clutch |
| Brainrot | Unhinged internet | sigma, ohio, skibidi, based, touch grass |
| NYC | NYC street | deadass, mad, brick, on god, wildin |
| Chill | Casual, mostly readable | yeah, nah, kinda, honestly, lowkey |

---

## Tech stack

| Layer | Technology |
|---|---|
| Extension frontend | Chrome MV3, TypeScript, Vite, React |
| Backend | Python, FastAPI, uvicorn |
| AI model | Qwen/Qwen2.5-3B-Instruct via HuggingFace Inference API |
| Caching | SQLite (server-side), in-memory Map (extension) |
| Rate limiting | slowapi |
| Fine-tuning | Unsloth + QLoRA + TRL (Google Colab) |
| Deployment | Render free tier |

---

## Development phases

| Phase | Goal | Status |
|---|---|---|
| 1 | Working demo with Qwen2.5-3B via HF API | Ready to run |
| 2 | Generate synthetic slang dataset | See `training/` |
| 3 | QLoRA fine-tune on Google Colab | See `training/` |
| 4 | Swap to fine-tuned model, redeploy | One env var change |
| 5 | Chrome Web Store submission | After phase 4 |

---

## Environment variables

All configuration lives in `backend/.env`. See [backend/.env.example](backend/.env.example) for the full list.

The only required variable to get started is `HF_TOKEN`.

---

## Safety

- Prompt injection patterns are blocked before reaching the model
- Output is scanned against a blocklist before being sent to the extension
- Rate limiting: 30 requests per minute per IP
- CORS is restricted to the Chrome extension origin and localhost

---

## After fine-tuning

Once you have trained and pushed your model to HuggingFace Hub, change one line in your Render dashboard (or `.env`):

```
HF_MODEL_ID=your-username/slangit-qwen2.5-3b
```

No code changes needed anywhere else.
