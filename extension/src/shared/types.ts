export type SlangMode = "genz" | "gamer" | "brainrot" | "nyc" | "chill";

export interface RewriteRequest {
  texts: string[];
  mode: SlangMode;
}

export interface RewriteResult {
  original: string;
  rewritten: string;
  cached: boolean;
}

export interface RewriteResponse {
  results: RewriteResult[];
}

// Messages between popup ↔ background ↔ content script
export type ExtensionMessage =
  | { type: "REWRITE_PAGE"; mode: SlangMode }
  | { type: "RESTORE_PAGE" }
  | { type: "SET_MODE"; mode: SlangMode }
  | { type: "GET_STATE" };

export type BackgroundMessage =
  | { type: "API_REWRITE"; texts: string[]; mode: SlangMode };

export interface PageState {
  active: boolean;
  mode: SlangMode;
}
