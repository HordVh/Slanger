import { ExtensionMessage, RewriteResult, SlangMode } from "@/shared/types";
import { extractTextNodes, replaceNodeText } from "./domUtils";
import { batchArray } from "./textBatcher";

// node → its original text (for restore)
const originalTexts = new Map<Text, string>();
// original text string → rewritten (session cache)
const sessionCache = new Map<string, string>();

let isActive = false;
let currentMode: SlangMode = "genz";

// ─── Message handler ────────────────────────────────────────────────────────

chrome.runtime.onMessage.addListener(
  (message: ExtensionMessage, _sender, sendResponse) => {
    switch (message.type) {
      case "REWRITE_PAGE":
        if (!isActive) {
          currentMode = message.mode;
          rewritePage(message.mode).then(() => sendResponse({ ok: true }));
        } else {
          sendResponse({ ok: true, skipped: "already active" });
        }
        break;

      case "RESTORE_PAGE":
        restorePage();
        sendResponse({ ok: true });
        break;

      case "GET_STATE":
        sendResponse({ active: isActive, mode: currentMode });
        break;

      default:
        sendResponse({ ok: false, error: "unknown message type" });
    }
    return true; // keep channel open for async sendResponse
  }
);

// ─── Core logic ─────────────────────────────────────────────────────────────

async function rewritePage(mode: SlangMode): Promise<void> {
  isActive = true;

  const nodes = extractTextNodes(document.body);
  const batches = batchArray(nodes);

  for (const batch of batches) {
    const texts: string[] = [];
    const batchNodes: Text[] = [];

    for (const node of batch) {
      const text = node.textContent?.trim() ?? "";
      if (!text) continue;

      if (sessionCache.has(text)) {
        // Use session cache — no API call needed
        if (!originalTexts.has(node)) originalTexts.set(node, node.textContent ?? "");
        replaceNodeText(node, sessionCache.get(text)!);
      } else {
        texts.push(text);
        batchNodes.push(node);
      }
    }

    if (texts.length === 0) continue;

    try {
      const results: RewriteResult[] = await chrome.runtime.sendMessage({
        type: "API_REWRITE",
        texts,
        mode,
      });

      for (let i = 0; i < results.length; i++) {
        const node = batchNodes[i];
        const { original, rewritten } = results[i];

        if (!originalTexts.has(node)) {
          originalTexts.set(node, node.textContent ?? "");
        }
        sessionCache.set(original, rewritten);
        if (rewritten !== original) {
          replaceNodeText(node, rewritten);
        }
      }
    } catch (err) {
      console.warn("[SlangIt] batch failed:", err);
    }
  }
}

function restorePage(): void {
  originalTexts.forEach((original, node) => {
    node.textContent = original;
  });
  originalTexts.clear();
  isActive = false;
}
