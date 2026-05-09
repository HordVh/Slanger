"""
Synthetic dataset generator.

Uses the HuggingFace Inference API (Qwen/Qwen2.5-3B-Instruct) to generate
formal → slang pairs and writes them as a JSONL file ready for fine-tuning.

Usage:
    pip install huggingface_hub
    HF_TOKEN=hf_xxx python generate_dataset.py --output data/dataset.jsonl --count 1000
"""

import argparse
import json
import random
import time
import logging
from pathlib import Path
from huggingface_hub import InferenceClient

logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")
log = logging.getLogger(__name__)

# ── Seed sentences ────────────────────────────────────────────────────────────
# Mix of registers: business, academic, news, instructions, questions.
# Expand this list — the more variety the better.
SEED_SENTENCES = [
    "I would like to schedule a meeting for tomorrow morning.",
    "Please submit your report by the end of the business day.",
    "I am currently experiencing technical difficulties.",
    "Could you please clarify your previous statement?",
    "The results were not what we had anticipated.",
    "I need to inform you that your request has been denied.",
    "Please ensure all team members are notified of the schedule change.",
    "The project deadline has been extended by one week.",
    "I appreciate your patience during this process.",
    "We regret to inform you that the item is no longer available.",
    "The committee has decided to postpone the event.",
    "I will get back to you as soon as possible.",
    "This document requires your immediate attention.",
    "Please review the attached file at your earliest convenience.",
    "I am writing to follow up on our previous conversation.",
    "The application has been received and is under review.",
    "We apologize for any inconvenience this may have caused.",
    "The presentation was very informative and well-structured.",
    "Please do not hesitate to reach out if you have questions.",
    "I would strongly recommend reconsidering your approach.",
    "The weather forecast predicts rain for the remainder of the week.",
    "The economy has been experiencing significant growth this quarter.",
    "It is imperative that we address this issue immediately.",
    "I was unable to attend the meeting due to a prior commitment.",
    "The new software update introduces several performance improvements.",
    "Could you send me the relevant documents when you get a chance?",
    "I am not entirely sure I understand what you are trying to say.",
    "The food at the restaurant was exceptional and the service was great.",
    "We have successfully completed the first phase of the project.",
    "I do not have enough information to make a decision at this time.",
    "The meeting has been rescheduled to next Wednesday at 2 PM.",
    "I appreciate the effort you have put into this project.",
    "Please be advised that the office will be closed on Monday.",
    "I am looking forward to hearing your thoughts on this matter.",
    "The candidate demonstrated excellent communication skills.",
    "The team worked incredibly hard to deliver the product on time.",
    "I am afraid I will not be able to make it to the event.",
    "Please ensure that all safety protocols are followed at all times.",
    "The proposal has been submitted for final approval.",
    "This is an excellent opportunity that we should not pass up.",
]

SYSTEM_PROMPT = """You rewrite formal or neutral English sentences into casual Gen Z internet slang.

Rules:
- Preserve the exact meaning
- Sound like a real person texting a friend
- Use natural slang: ngl, fr, lowkey, no cap, tbh, bro, lol, lmao, deadass, idk, imo, rn, yk
- Keep similar length — do not pad with extra words
- Do NOT use slurs or explicit content
- Return ONLY the rewritten sentence, nothing else"""

INSTRUCTION = (
    "Rewrite this text in casual internet slang while preserving the original meaning."
)


def generate_pair(client: InferenceClient, formal: str) -> dict | None:
    try:
        response = client.chat_completion(
            messages=[
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": formal},
            ],
            max_tokens=150,
            temperature=0.8,
            top_p=0.92,
        )
        slang = response.choices[0].message.content
        if not slang:
            return None
        slang = slang.strip().strip('"').strip("'")
        # Skip if output is nearly identical to input
        if slang.lower() == formal.lower():
            return None
        return {"instruction": INSTRUCTION, "input": formal, "output": slang}
    except Exception as e:
        log.warning("Failed for %r: %s", formal[:50], e)
        return None


def augment_sentences(seeds: list[str], target_count: int) -> list[str]:
    """Simple augmentation: shuffle words slightly, vary tense markers."""
    augmented = list(seeds)
    templates = [
        "Please be aware that {s}",
        "I wanted to let you know that {s}",
        "Just a reminder that {s}",
        "For your information, {s}",
    ]
    while len(augmented) < target_count:
        base = random.choice(seeds).lower().rstrip(".")
        template = random.choice(templates)
        augmented.append(template.format(s=base) + ".")
    return augmented[:target_count]


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", default="data/dataset.jsonl")
    parser.add_argument("--count", type=int, default=500)
    parser.add_argument("--model", default="Qwen/Qwen2.5-3B-Instruct")
    parser.add_argument("--delay", type=float, default=1.5,
                        help="Seconds between requests (respect rate limits)")
    args = parser.parse_args()

    import os
    token = os.environ.get("HF_TOKEN", "")
    client = InferenceClient(model=args.model, token=token or None)

    sentences = augment_sentences(SEED_SENTENCES, args.count)
    random.shuffle(sentences)

    output_path = Path(args.output)
    output_path.parent.mkdir(parents=True, exist_ok=True)

    results = []
    for i, sentence in enumerate(sentences):
        pair = generate_pair(client, sentence)
        if pair:
            results.append(pair)
            log.info("[%d/%d] ✓ %s -> %s", i + 1, args.count, sentence[:40], pair["output"][:40])
        else:
            log.info("[%d/%d] ✗ skipped", i + 1, args.count)
        time.sleep(args.delay)

    with open(output_path, "w", encoding="utf-8") as f:
        for item in results:
            f.write(json.dumps(item, ensure_ascii=False) + "\n")

    log.info("Done. Saved %d examples to %s", len(results), output_path)


if __name__ == "__main__":
    main()
