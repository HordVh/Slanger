import { BackgroundMessage, RewriteResult } from "@/shared/types";
import { rewriteTexts } from "./apiClient";

chrome.runtime.onMessage.addListener(
  (message: BackgroundMessage, _sender, sendResponse) => {
    if (message.type === "API_REWRITE") {
      rewriteTexts(message.texts, message.mode)
        .then((results: RewriteResult[]) => sendResponse(results))
        .catch((err: Error) => {
          console.error("[SlangIt BG] API error:", err.message);
          // Return originals on failure so the page doesn't break
          sendResponse(
            message.texts.map((t) => ({ original: t, rewritten: t, cached: false }))
          );
        });
      return true; // async
    }
  }
);
