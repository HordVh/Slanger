# SlangIt — Chrome Extension

Chrome Manifest V3 extension built with TypeScript, Vite, and React. It scans the visible text on any webpage and replaces it with internet slang by calling the SlangIt backend API.

---

## Folder structure

```
extension/
├── public/
│   ├── manifest.json          ← Chrome extension manifest (copied to dist/ at build time)
│   └── icons/                 ← Extension icons (16px, 48px, 128px PNGs go here)
├── src/
│   ├── popup/
│   │   ├── popup.html         ← Popup entry point HTML
│   │   ├── main.tsx           ← React root mount
│   │   └── App.tsx            ← Popup UI: mode selector + toggle button
│   ├── content/
│   │   ├── content.ts         ← Content script: DOM walker + text replacer
│   │   ├── domUtils.ts        ← TreeWalker helpers, text node extractor
│   │   └── textBatcher.ts     ← Splits node arrays into batches
│   ├── background/
│   │   ├── background.ts      ← Service worker: routes messages to API
│   │   ├── apiClient.ts       ← Calls the FastAPI backend, checks memory cache
│   │   └── cache.ts           ← In-memory LRU cache (per session)
│   └── shared/
│       ├── types.ts           ← Shared TypeScript types for all layers
│       └── constants.ts       ← API URL, batch size, skip tag list
├── dist/                      ← Built extension — load this folder in Chrome
├── package.json
├── tsconfig.json
└── vite.config.ts
```

---

## How the three pieces communicate

```
[popup.html / App.tsx]
     user clicks "Slangify"
           |
           | chrome.tabs.sendMessage({type: "REWRITE_PAGE", mode})
           v
[content.ts]  ← runs inside the webpage
     walks DOM, collects text nodes
           |
           | chrome.runtime.sendMessage({type: "API_REWRITE", texts, mode})
           v
[background.ts]  ← service worker
     checks memory cache
     calls FastAPI backend if not cached
           |
           | returns RewriteResult[]
           v
[content.ts]
     replaces text nodes in the DOM
```

---

## Step 1 — Prerequisites

- **Node.js 20+** — download at [nodejs.org](https://nodejs.org)
- Google Chrome

---

## Step 2 — Install dependencies

```bash
cd extension
npm install
```

---

## Step 3 — Configure the API URL

By default the extension talks to `http://localhost:8000/api` (the backend running on your machine).

If you have deployed the backend to Render (or anywhere else), create a `.env.local` file:

```bash
# extension/.env.local
VITE_API_URL=https://your-slangit-api.onrender.com/api
```

This file is picked up automatically by Vite at build time. Never commit it to git.

---

## Step 4 — Build the extension

```bash
npm run build
```

This produces the `dist/` folder containing everything Chrome needs.

To automatically rebuild whenever you change a source file (useful during development):

```bash
npm run dev
```

---

## Step 5 — Load the extension in Chrome

1. Open Chrome and go to `chrome://extensions`
2. Enable **Developer mode** using the toggle in the top-right corner
3. Click **Load unpacked**
4. Navigate to and select the `extension/dist/` folder
5. The SlangIt icon appears in your Chrome toolbar

> Every time you rebuild (`npm run build`), Chrome automatically reloads the extension. You may need to refresh the webpage you are testing on.

---

## Step 6 — Use it

1. Navigate to any webpage (news site, Wikipedia, Reddit, etc.)
2. Click the **SlangIt** icon in the Chrome toolbar
3. Select a slang mode using the buttons:

| Button | Mode | Style |
|---|---|---|
| ✨ Gen Z | `genz` | no cap, fr, lowkey, ngl, bussin |
| 🎮 Gamer | `gamer` | gg, ez, L, W, skill issue, clutch |
| 🧠 Brainrot | `brainrot` | sigma, ohio, skibidi, based |
| 🗽 NYC | `nyc` | deadass, mad, brick, on god |
| 😎 Chill | `chill` | yeah, nah, kinda, honestly |

4. Click **Slangify Page** — the page text updates in a few seconds
5. Click **Restore Page** to get the original text back

---

## How text replacement works

The content script uses a `TreeWalker` to find all text nodes on the page. It skips:

- `<script>`, `<style>`, `<noscript>` — never touch code
- `<input>`, `<textarea>`, `<select>`, `<button>` — never break forms
- `<code>`, `<pre>`, `<kbd>` — leave code blocks alone
- Any element with `contenteditable` — leave editable areas alone
- Nodes shorter than 8 characters or longer than 800 characters
- Nodes where fewer than 50% of characters are letters (likely code or symbols)

Text is batched into groups of 25 nodes per API call to stay within rate limits.

Original text is stored in memory so **Restore Page** always works, even after multiple rewrites.

---

## Caching

There are two cache layers:

| Layer | Where | Lifetime |
|---|---|---|
| Background service worker | In-memory `Map` (up to 1,000 entries, LRU eviction) | Until extension reloads |
| Content script | In-memory `Map` | Until tab is closed |
| Server-side | SQLite in the backend | 48 hours |

If the same text appears multiple times on a page it is only sent to the API once.

---

## Adding icons

The manifest references icon files that you need to add to `public/icons/`:

```
public/icons/icon16.png    ← 16×16 px
public/icons/icon48.png    ← 48×48 px
public/icons/icon128.png   ← 128×128 px
```

For development you can use any square PNG and rename it. Free icon generators: [favicon.io](https://favicon.io), [realfavicongenerator.net](https://realfavicongenerator.net).

Without the icons the extension still works — Chrome just shows a default grey icon.

---

## Common errors

| Error | Cause | Fix |
|---|---|---|
| "Could not reach the page" in popup | Content script not injected | Reload the tab, then try again |
| Page text does not change | Backend not running | Start the backend first (`uvicorn app.main:app --reload`) |
| Extension not visible after build | Old dist loaded | Click the refresh icon on the extension card in `chrome://extensions` |
| `Cannot find module '@/shared/...'` | TypeScript path alias missing | Make sure `tsconfig.json` has the `paths` entry for `@/*` |
| API calls fail with CORS error | Wrong origin | Check `ALLOWED_ORIGINS` in `backend/.env` |

---

## Project scripts

| Command | What it does |
|---|---|
| `npm install` | Install all dependencies |
| `npm run build` | Build for production into `dist/` |
| `npm run dev` | Build and watch for changes |
