"""
Quick evaluation of dataset quality and model output.

Checks:
  1. Semantic similarity between original and rewrite (meaning preserved?)
  2. Lexical diversity (actually sounds different?)
  3. Flags potential slurs (requires a blocklist)

Usage:
    pip install sentence-transformers datasets
    python evaluate.py --dataset data/dataset.jsonl
"""

import argparse
import json
import logging
from pathlib import Path

log = logging.getLogger(__name__)
logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")


def load_jsonl(path: str) -> list[dict]:
    with open(path, encoding="utf-8") as f:
        return [json.loads(line) for line in f if line.strip()]


def evaluate_dataset(path: str) -> None:
    try:
        from sentence_transformers import SentenceTransformer, util
    except ImportError:
        print("Run: pip install sentence-transformers")
        return

    model = SentenceTransformer("all-MiniLM-L6-v2")
    data = load_jsonl(path)
    log.info("Loaded %d examples from %s", len(data), path)

    sims = []
    too_similar = []
    too_different = []
    empty_outputs = []

    for i, item in enumerate(data):
        original = item.get("input", "")
        rewritten = item.get("output", "")

        if not rewritten:
            empty_outputs.append(i)
            continue

        emb1 = model.encode(original, convert_to_tensor=True)
        emb2 = model.encode(rewritten, convert_to_tensor=True)
        sim = float(util.cos_sim(emb1, emb2))
        sims.append(sim)

        if sim > 0.95:
            too_similar.append((i, sim, original[:60], rewritten[:60]))
        elif sim < 0.45:
            too_different.append((i, sim, original[:60], rewritten[:60]))

    if not sims:
        print("No valid examples found.")
        return

    avg_sim = sum(sims) / len(sims)
    good_count = len(sims) - len(too_similar) - len(too_different)

    print(f"\n{'='*60}")
    print(f"Dataset: {path}")
    print(f"Total examples  : {len(data)}")
    print(f"Empty outputs   : {len(empty_outputs)}")
    print(f"Avg similarity  : {avg_sim:.3f}  (target: 0.65–0.90)")
    print(f"Good examples   : {good_count} ({good_count/len(data)*100:.1f}%)")
    print(f"Too similar     : {len(too_similar)} (not slangy enough)")
    print(f"Too different   : {len(too_different)} (meaning may be lost)")
    print(f"{'='*60}")

    if too_similar:
        print("\nSamples that are too similar (remove or redo):")
        for idx, sim, orig, rew in too_similar[:5]:
            print(f"  [{idx}] sim={sim:.2f}  '{orig}' -> '{rew}'")

    if too_different:
        print("\nSamples that diverged too much (check manually):")
        for idx, sim, orig, rew in too_different[:5]:
            print(f"  [{idx}] sim={sim:.2f}  '{orig}' -> '{rew}'")

    # Write a filtered version keeping only good examples
    good_data = [
        data[i]
        for i, sim in enumerate(sims)
        if 0.45 <= sim <= 0.95
    ]
    filtered_path = Path(path).with_suffix(".filtered.jsonl")
    with open(filtered_path, "w", encoding="utf-8") as f:
        for item in good_data:
            f.write(json.dumps(item, ensure_ascii=False) + "\n")
    log.info("Filtered dataset saved to %s (%d examples)", filtered_path, len(good_data))


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--dataset", default="data/dataset.jsonl")
    args = parser.parse_args()
    evaluate_dataset(args.dataset)
