import { RewriteRequest, RewriteResponse, RewriteResult } from "@/shared/types";
import { API_BASE_URL } from "@/shared/constants";
import { getCached, setCached } from "./cache";

export async function rewriteTexts(
  texts: string[],
  mode: string
): Promise<RewriteResult[]> {
  // Check background-level cache first
  const uncachedTexts: string[] = [];
  const uncachedIndices: number[] = [];
  const results: (RewriteResult | null)[] = texts.map((text, i) => {
    const key = `${mode}:${text}`;
    const hit = getCached(key);
    if (hit !== undefined) {
      return { original: text, rewritten: hit, cached: true };
    }
    uncachedTexts.push(text);
    uncachedIndices.push(i);
    return null;
  });

  if (uncachedTexts.length > 0) {
    const body: RewriteRequest = { texts: uncachedTexts, mode: mode as any };
    const response = await fetch(`${API_BASE_URL}/rewrite`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(body),
    });

    if (!response.ok) {
      throw new Error(`API error ${response.status}: ${await response.text()}`);
    }

    const data: RewriteResponse = await response.json();

    data.results.forEach((result, i) => {
      const originalIndex = uncachedIndices[i];
      results[originalIndex] = result;
      setCached(`${mode}:${result.original}`, result.rewritten);
    });
  }

  return results.map((r, i) =>
    r ?? { original: texts[i], rewritten: texts[i], cached: false }
  );
}
