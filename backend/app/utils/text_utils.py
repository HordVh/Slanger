import re


def clean_text(text: str) -> str:
    """Strip control characters and normalize whitespace."""
    text = re.sub(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]", "", text)
    text = re.sub(r"\s+", " ", text)
    return text.strip()


def is_worth_rewriting(text: str) -> bool:
    """Skip text that is too short, too long, or looks like code/URLs."""
    stripped = text.strip()
    if len(stripped) < 8 or len(stripped) > 800:
        return False
    # Skip if it looks like a URL, email, or code identifier
    if re.match(r"^https?://", stripped):
        return False
    if re.match(r"^\S+@\S+\.\S+$", stripped):
        return False
    # Skip if >50% non-letter characters (likely code or markup)
    letters = sum(1 for c in stripped if c.isalpha())
    if letters / len(stripped) < 0.5:
        return False
    return True


def chunk_text(text: str, max_chars: int = 600) -> list[str]:
    """Split long text at sentence boundaries."""
    if len(text) <= max_chars:
        return [text]

    sentences = re.split(r"(?<=[.!?])\s+", text)
    chunks: list[str] = []
    current = ""

    for sentence in sentences:
        if len(current) + len(sentence) + 1 <= max_chars:
            current = f"{current} {sentence}".strip()
        else:
            if current:
                chunks.append(current)
            current = sentence

    if current:
        chunks.append(current)

    return chunks if chunks else [text[:max_chars]]
