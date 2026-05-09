from typing import Final

SLANG_MODES: Final[dict[str, str]] = {
    "genz": (
        "Gen Z internet slang. Use: no cap, bussin, slay, lowkey, highkey, fr, ngl, tbh, "
        "it's giving, understood the assignment, rent free, delulu, rizz, mid, bet, periodt"
    ),
    "gamer": (
        "gamer slang. Use: gg, ez, noob, OP, L, W, grind, loot, respawn, afk, GG, "
        "carried, clutch, glitched, respawn, based, skill issue"
    ),
    "brainrot": (
        "unhinged internet brainrot. Use: sigma, based, touch grass, npc behavior, "
        "W rizz, ohio, skibidi, gyatt, rizzler, mewing, looksmaxxing, no cap on god"
    ),
    "nyc": (
        "NYC street slang. Use: deadass, no cap, mad, brick, son, b, word, fam, "
        "on god, wildin, bussin, sheesh, facts, you buggin, yo"
    ),
    "chill": (
        "casual relaxed speech. Drop formality but stay mostly readable. "
        "Use: yeah, nah, tbh, kinda, lowkey, honestly, idk, basically, literally"
    ),
}

_BASE_RULES = """Rules (follow all of them strictly):
- Preserve the EXACT meaning and intent of the original
- Sound natural, like a real person texting — not random slang words thrown together
- Keep a similar length — do not pad or over-explain
- Do NOT use racial slurs, hate speech, or explicit sexual content
- Return ONLY the rewritten text — no explanation, no quotes, no prefix like "Here is..." """

_FEW_SHOT_EXAMPLES = [
    ("Thank you very much for your assistance.", "ngl appreciate it fr"),
    ("I do not understand what you are saying.", "bro i got no clue what ur yappin about"),
    ("Please ensure you complete the assignment on time.", "yo don't forget to turn that in lol"),
    ("The weather today is quite pleasant.", "weather kinda slaps rn ngl"),
    ("I need more time to complete this task.", "i deadass need more time for this"),
    ("I was not expecting that outcome.", "bro i did NOT see that coming"),
    ("Could you please clarify your previous statement?", "wait what did u even mean by that"),
    ("The project has been completed successfully.", "we cooked fr the project is done"),
]

def build_system_prompt(mode: str = "genz") -> str:
    style = SLANG_MODES.get(mode, SLANG_MODES["genz"])
    examples = "\n".join(
        f'Input: "{inp}"\nOutput: {out}'
        for inp, out in _FEW_SHOT_EXAMPLES
    )
    return (
        f"You rewrite text in {style}.\n\n"
        f"{_BASE_RULES}\n\n"
        f"Examples:\n{examples}"
    )
