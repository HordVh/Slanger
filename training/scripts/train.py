"""
QLoRA fine-tuning script for Qwen2.5-3B-Instruct on the slang dataset.

Designed to run on Google Colab free T4 GPU (~15 GB VRAM).
Uses Unsloth for 2x speed + memory efficiency.

Install in Colab:
    !pip install -q unsloth trl peft bitsandbytes datasets transformers accelerate

Usage:
    python train.py --dataset data/dataset.filtered.jsonl --output outputs/slangit-lora
"""

import argparse
import json
import os
from pathlib import Path

# ── Alpaca prompt template ────────────────────────────────────────────────────
ALPACA_TEMPLATE = """\
Below is an instruction that describes a task, paired with an input. Write a response.

### Instruction:
{instruction}

### Input:
{input}

### Response:
{output}"""


def load_jsonl(path: str) -> list[dict]:
    with open(path, encoding="utf-8") as f:
        return [json.loads(line) for line in f if line.strip()]


def format_example(example: dict) -> dict:
    return {
        "text": ALPACA_TEMPLATE.format(
            instruction=example["instruction"],
            input=example["input"],
            output=example["output"],
        )
    }


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--dataset", default="data/dataset.filtered.jsonl")
    parser.add_argument("--model",   default="Qwen/Qwen2.5-3B-Instruct")
    parser.add_argument("--output",  default="outputs/slangit-lora")
    parser.add_argument("--max_steps",   type=int,   default=300)
    parser.add_argument("--batch_size",  type=int,   default=4)
    parser.add_argument("--grad_accum",  type=int,   default=4)
    parser.add_argument("--lr",          type=float, default=2e-4)
    parser.add_argument("--lora_rank",   type=int,   default=16)
    parser.add_argument("--max_seq_len", type=int,   default=512)
    parser.add_argument("--push_to_hub", action="store_true")
    parser.add_argument("--hub_model_id", default="")
    args = parser.parse_args()

    # ── Imports (heavy — only after args are parsed) ─────────────────────────
    import torch
    from datasets import Dataset
    from unsloth import FastLanguageModel
    from trl import SFTTrainer
    from transformers import TrainingArguments

    print(f"Loading model: {args.model}")
    model, tokenizer = FastLanguageModel.from_pretrained(
        model_name=args.model,
        max_seq_length=args.max_seq_len,
        dtype=None,         # auto-detect bf16/fp16
        load_in_4bit=True,  # QLoRA
    )

    model = FastLanguageModel.get_peft_model(
        model,
        r=args.lora_rank,
        target_modules=[
            "q_proj", "k_proj", "v_proj", "o_proj",
            "gate_proj", "up_proj", "down_proj",
        ],
        lora_alpha=args.lora_rank,
        lora_dropout=0.05,
        bias="none",
        use_gradient_checkpointing="unsloth",
        random_state=42,
    )

    # ── Dataset ───────────────────────────────────────────────────────────────
    raw_data = load_jsonl(args.dataset)
    formatted = [format_example(ex) for ex in raw_data]
    dataset = Dataset.from_list(formatted)

    # 90/10 train/val split
    split = dataset.train_test_split(test_size=0.1, seed=42)
    train_dataset = split["train"]
    eval_dataset  = split["test"]

    print(f"Train: {len(train_dataset)}  Val: {len(eval_dataset)}")

    # ── Training ──────────────────────────────────────────────────────────────
    training_args = TrainingArguments(
        per_device_train_batch_size=args.batch_size,
        gradient_accumulation_steps=args.grad_accum,
        warmup_steps=20,
        max_steps=args.max_steps,
        learning_rate=args.lr,
        fp16=not torch.cuda.is_bf16_supported(),
        bf16=torch.cuda.is_bf16_supported(),
        logging_steps=10,
        eval_strategy="steps",
        eval_steps=50,
        save_steps=100,
        output_dir=args.output,
        optim="adamw_8bit",
        seed=42,
    )

    trainer = SFTTrainer(
        model=model,
        tokenizer=tokenizer,
        train_dataset=train_dataset,
        eval_dataset=eval_dataset,
        dataset_text_field="text",
        max_seq_length=args.max_seq_len,
        dataset_num_proc=2,
        args=training_args,
    )

    print("Starting training...")
    trainer.train()

    # ── Save ──────────────────────────────────────────────────────────────────
    output_path = Path(args.output)
    model.save_pretrained(str(output_path / "lora_adapter"))
    tokenizer.save_pretrained(str(output_path / "lora_adapter"))
    print(f"LoRA adapter saved to {output_path / 'lora_adapter'}")

    # Merge and export as 4-bit for deployment
    merged_path = str(output_path / "merged_4bit")
    model.save_pretrained_merged(merged_path, tokenizer, save_method="merged_4bit_forced")
    print(f"Merged 4-bit model saved to {merged_path}")

    if args.push_to_hub and args.hub_model_id:
        model.push_to_hub_merged(
            args.hub_model_id,
            tokenizer,
            save_method="merged_4bit_forced",
            token=os.environ.get("HF_TOKEN", ""),
        )
        print(f"Pushed to HuggingFace Hub: {args.hub_model_id}")


if __name__ == "__main__":
    main()
