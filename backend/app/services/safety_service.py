import re
from typing import Final

# Prompt injection patterns — block before sending to the model
_INJECTION_PATTERNS: Final[list[str]] = [
    r"ignore\s+(previous|above|all)\s+instructions?",
    r"you\s+are\s+now",
    r"act\s+as\s+",
    r"system\s*prompt",
    r"<\|.*?\|>",           # special tokens like <|im_start|>
    r"###\s*(system|instruction)",
    r"jailbreak",
    r"dan\s+mode",
]

_COMPILED_INJECTION = [re.compile(p, re.IGNORECASE) for p in _INJECTION_PATTERNS]

# Hate speech / slur blocklist for output scanning.
# Keep this list in a separate file in production and expand it.
# Using a minimal placeholder set here — replace with a real list.
_OUTPUT_BLOCKLIST: Final[set[str]] = {
    # Add actual slurs here from a maintained list like:
    # https://github.com/zacanger/profane-words (check license)
    # Keeping empty in source — populate before deployment
}


def is_safe_input(text: str) -> bool:
    """Return False if the input looks like a prompt injection attempt."""
    for pattern in _COMPILED_INJECTION:
        if pattern.search(text):
            return False
    return True


def is_safe_output(text: str) -> bool:
    """Return False if the model output contains blocked terms."""
    lower = text.lower()
    return not any(term in lower for term in _OUTPUT_BLOCKLIST)


def sanitize_input(text: str) -> str:
    """Strip null bytes and dangerous control characters."""
    text = re.sub(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]", "", text)
    return text[:800]  # hard cap
