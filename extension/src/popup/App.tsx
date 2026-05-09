import { useState, useEffect, useCallback } from "react";
import { SlangMode, ExtensionMessage } from "@/shared/types";

const MODES: { value: SlangMode; label: string; emoji: string }[] = [
  { value: "genz",    label: "Gen Z",    emoji: "✨" },
  { value: "gamer",   label: "Gamer",    emoji: "🎮" },
  { value: "brainrot",label: "Brainrot", emoji: "🧠" },
  { value: "nyc",     label: "NYC",      emoji: "🗽" },
  { value: "chill",   label: "Chill",    emoji: "😎" },
];

type Status = "idle" | "loading" | "active" | "error";

export default function App() {
  const [mode, setMode]     = useState<SlangMode>("genz");
  const [status, setStatus] = useState<Status>("idle");
  const [error, setError]   = useState<string>("");

  // Restore persisted state when popup opens
  useEffect(() => {
    chrome.storage.local.get(["slangit_mode", "slangit_active"], (data) => {
      if (data.slangit_mode) setMode(data.slangit_mode as SlangMode);
      if (data.slangit_active) setStatus("active");
    });
  }, []);

  const sendToTab = useCallback(
    async (message: ExtensionMessage) => {
      const [tab] = await chrome.tabs.query({ active: true, currentWindow: true });
      if (!tab?.id) {
        setError("No active tab found.");
        setStatus("error");
        return;
      }
      await chrome.tabs.sendMessage(tab.id, message);
    },
    []
  );

  async function handleToggle() {
    setError("");

    if (status === "active") {
      setStatus("loading");
      await sendToTab({ type: "RESTORE_PAGE" });
      await chrome.storage.local.set({ slangit_active: false });
      setStatus("idle");
    } else {
      setStatus("loading");
      try {
        await sendToTab({ type: "REWRITE_PAGE", mode });
        await chrome.storage.local.set({ slangit_active: true, slangit_mode: mode });
        setStatus("active");
      } catch (e) {
        setError("Could not reach the page. Reload and try again.");
        setStatus("error");
      }
    }
  }

  function handleModeChange(newMode: SlangMode) {
    setMode(newMode);
    chrome.storage.local.set({ slangit_mode: newMode });
  }

  const isActive  = status === "active";
  const isLoading = status === "loading";

  return (
    <div style={styles.container}>
      {/* Header */}
      <div style={styles.header}>
        <span style={styles.logo}>🔥</span>
        <span style={styles.title}>SlangIt</span>
        {isActive && <span style={styles.badge}>ON</span>}
      </div>

      {/* Mode selector */}
      <div style={styles.modeGrid}>
        {MODES.map((m) => (
          <button
            key={m.value}
            onClick={() => handleModeChange(m.value)}
            disabled={isLoading}
            style={{
              ...styles.modeBtn,
              ...(mode === m.value ? styles.modeBtnActive : {}),
            }}
          >
            <span>{m.emoji}</span>
            <span style={{ fontSize: 10 }}>{m.label}</span>
          </button>
        ))}
      </div>

      {/* Main button */}
      <button
        onClick={handleToggle}
        disabled={isLoading}
        style={{
          ...styles.mainBtn,
          background: isActive ? "#dc2626" : isLoading ? "#374151" : "#16a34a",
          cursor: isLoading ? "not-allowed" : "pointer",
        }}
      >
        {isLoading ? "Working..." : isActive ? "Restore Page" : "Slangify Page"}
      </button>

      {/* Error */}
      {status === "error" && (
        <p style={styles.errorText}>{error}</p>
      )}

      {/* Footer */}
      <p style={styles.footer}>
        {isActive ? `Mode: ${mode} • Click to restore` : "Click to transform this page"}
      </p>
    </div>
  );
}

const styles: Record<string, React.CSSProperties> = {
  container: {
    padding: "16px",
    display: "flex",
    flexDirection: "column",
    gap: "12px",
  },
  header: {
    display: "flex",
    alignItems: "center",
    gap: "8px",
  },
  logo: { fontSize: "22px" },
  title: { fontSize: "18px", fontWeight: 700, letterSpacing: "-0.5px" },
  badge: {
    marginLeft: "auto",
    background: "#16a34a",
    color: "#fff",
    fontSize: "10px",
    fontWeight: 700,
    padding: "2px 6px",
    borderRadius: "999px",
    letterSpacing: "1px",
  },
  modeGrid: {
    display: "grid",
    gridTemplateColumns: "repeat(5, 1fr)",
    gap: "4px",
  },
  modeBtn: {
    display: "flex",
    flexDirection: "column",
    alignItems: "center",
    gap: "2px",
    padding: "6px 2px",
    background: "#1f1f1f",
    border: "1px solid #333",
    borderRadius: "6px",
    color: "#aaa",
    fontSize: "14px",
    cursor: "pointer",
    transition: "all 0.15s",
  },
  modeBtnActive: {
    background: "#2563eb",
    border: "1px solid #3b82f6",
    color: "#fff",
  },
  mainBtn: {
    width: "100%",
    padding: "11px",
    border: "none",
    borderRadius: "8px",
    color: "#fff",
    fontSize: "14px",
    fontWeight: 700,
    transition: "background 0.2s",
  },
  errorText: {
    fontSize: "11px",
    color: "#f87171",
    textAlign: "center",
  },
  footer: {
    fontSize: "11px",
    color: "#555",
    textAlign: "center",
  },
};
