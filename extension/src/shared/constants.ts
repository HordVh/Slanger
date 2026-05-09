// Change to your deployed backend URL before publishing.
// Vite replaces import.meta.env.VITE_API_URL at build time.
export const API_BASE_URL: string =
  (import.meta.env.VITE_API_URL as string | undefined) ??
  "http://localhost:8000/api";

export const BATCH_SIZE = 25;   // text nodes per API request
export const MIN_TEXT_LENGTH = 8;
export const MAX_TEXT_LENGTH = 800;

export const SKIP_TAGS = new Set([
  "SCRIPT",
  "STYLE",
  "NOSCRIPT",
  "IFRAME",
  "INPUT",
  "TEXTAREA",
  "SELECT",
  "BUTTON",
  "CODE",
  "PRE",
  "KBD",
  "MATH",
  "SVG",
]);
