# SlangIt — Training

Scripts for generating a synthetic slang dataset and fine-tuning Qwen2.5-3B-Instruct with QLoRA on Google Colab's free T4 GPU.

You do not need to do any of this for the Phase 1 MVP. The base model (Qwen2.5-3B-Instruct) plus good prompting already produces decent slang. Come back here once you have validated the concept and want higher quality output.

---

## Folder structure

```
training/
├── scripts/
│   ├── generate_dataset.py    ← Step 1: create formal→slang pairs using HF API
│   ├── evaluate.py            ← Step 2: filter low-quality pairs
│   └── train.py               ← Step 3: QLoRA fine-tune on Colab
├── data/                      ← Generated dataset files go here
│   ├── dataset.jsonl          ← Raw generated pairs
│   └── dataset.filtered.jsonl ← Quality-filtered pairs (train from this)
└── notebooks/                 ← (Optional) Colab-friendly notebook versions
```

---

## Overview of the pipeline

```
generate_dataset.py
   Uses HF Inference API (Qwen2.5-3B-Instruct)
   to write 500-1000 formal→slang sentence pairs
          |
          v
evaluate.py
   Uses sentence-transformers to score semantic similarity
   Filters out pairs where meaning was lost or nothing changed
   Saves dataset.filtered.jsonl
          |
          v
train.py  (run on Google Colab, not your laptop)
   Loads Qwen2.5-3B-Instruct in 4-bit via Unsloth
   Attaches LoRA adapters
   Trains for ~300 steps on the filtered dataset
   Saves merged 4-bit model
   Pushes to HuggingFace Hub
          |
          v
Backend env var update
   HF_MODEL_ID=your-username/slangit-qwen2.5-3b
```

---

## Step 1 — Generate the dataset

### Prerequisites

```bash
pip install huggingface_hub
```

### Run

```bash
cd training

HF_TOKEN=hf_your_token_here python scripts/generate_dataset.py \
  --output data/dataset.jsonl \
  --count 600
```

| Flag | Default | Description |
|---|---|---|
| `--output` | `data/dataset.jsonl` | Where to save the JSONL file |
| `--count` | `500` | Number of sentence pairs to generate |
| `--model` | `Qwen/Qwen2.5-3B-Instruct` | HF model to use for generation |
| `--delay` | `1.5` | Seconds between requests (respect rate limits) |

Generating 600 pairs takes about 20–30 minutes at the free tier rate limit. You can run it overnight.

### Output format (JSONL)

Each line is a JSON object:

```jsonl
{"instruction": "Rewrite this text in casual internet slang while preserving the original meaning.", "input": "Please submit your report by the end of the business day.", "output": "yo don't forget to send that report in by eod"}
{"instruction": "Rewrite this text in casual internet slang while preserving the original meaning.", "input": "I am currently experiencing technical difficulties.", "output": "bro my stuff is cooked rn"}
```

### Tips for better data

- The seed sentences in `generate_dataset.py` cover business, academic, and instructional writing. Add your own in the `SEED_SENTENCES` list to cover more domains.
- Run with `--count 1000` if you have time. More data = more consistent style.
- The script automatically augments the seed list with light variations to reach the target count.

---

## Step 2 — Evaluate and filter the dataset

This step removes pairs where:
- The rewrite is nearly identical to the original (nothing was slanged)
- The rewrite is so different that the meaning was lost
- The output is empty

### Prerequisites

```bash
pip install sentence-transformers datasets
```

### Run

```bash
python scripts/evaluate.py --dataset data/dataset.jsonl
```

The script prints a quality report and saves `data/dataset.filtered.jsonl` automatically.

### Understanding the output

```
============================================================
Dataset: data/dataset.jsonl
Total examples  : 600
Empty outputs   : 3
Avg similarity  : 0.76  (target: 0.65–0.90)
Good examples   : 541 (90.2%)
Too similar     : 38 (not slangy enough)
Too different   : 18 (meaning may be lost)
============================================================
```

- **Avg similarity 0.65–0.90** is the sweet spot — different enough to sound slangy, similar enough to preserve meaning
- **Too similar (>0.95)** — model just repeated the input. Discard.
- **Too different (<0.45)** — model hallucinated. Discard.

Always spot-check 20–30 examples manually before training. Run `head -30 data/dataset.filtered.jsonl` and read through them.

---

## Step 3 — Fine-tune on Google Colab

Fine-tuning runs on Colab's free T4 GPU (15 GB VRAM). It takes roughly 1–2 hours for 300 steps on 500 examples.

### Upload your files to Colab

1. Go to [colab.research.google.com](https://colab.research.google.com)
2. Create a new notebook
3. In the left sidebar, click the folder icon → upload `scripts/train.py` and `data/dataset.filtered.jsonl`

### Install dependencies in Colab

Paste this in the first cell and run it:

```python
!pip install -q unsloth trl peft bitsandbytes datasets transformers accelerate
```

This takes 2–3 minutes.

### Run training in Colab

Paste this in the next cell:

```python
import subprocess
result = subprocess.run([
    "python", "train.py",
    "--dataset", "dataset.filtered.jsonl",
    "--output", "outputs/slangit-lora",
    "--max_steps", "300",
    "--push_to_hub",
    "--hub_model_id", "your-hf-username/slangit-qwen2.5-3b",
], capture_output=True, text=True)
print(result.stdout[-3000:])
print(result.stderr[-1000:])
```

Replace `your-hf-username` with your actual HuggingFace username.

You also need to log in to HuggingFace inside Colab so it can push the model:

```python
from huggingface_hub import login
login("hf_your_token_here")
```

### Training flags

| Flag | Default | Description |
|---|---|---|
| `--max_steps` | `300` | Training steps. 200–400 is enough for style LoRA. |
| `--lora_rank` | `16` | LoRA rank. Higher = more capacity, more VRAM. |
| `--lr` | `2e-4` | Learning rate. Do not change unless you know why. |
| `--batch_size` | `4` | Per-device batch size. Reduce to 2 if you get OOM. |
| `--push_to_hub` | off | Add this flag to upload the model to HuggingFace Hub |
| `--hub_model_id` | — | Your HuggingFace repo name, e.g. `username/slangit-model` |

### What happens during training

1. Qwen2.5-3B-Instruct is loaded in 4-bit (QLoRA — saves ~8 GB of VRAM)
2. LoRA adapter layers are attached to the attention and MLP modules
3. Only the adapter weights are trained (the base model stays frozen)
4. After training, adapters are merged back into the base model
5. The merged model is saved as a 4-bit quantized file and optionally pushed to HuggingFace Hub

### Avoiding overfitting

With 500 examples and 300 steps the model will not overfit. Watch the eval loss in the Colab output — if it starts rising while train loss keeps dropping, stop training early with `--max_steps 150`.

---

## Step 4 — Switch the backend to your fine-tuned model

Once the model is on HuggingFace Hub, update `backend/.env`:

```env
HF_MODEL_ID=your-username/slangit-qwen2.5-3b
```

If deployed to Render, update the environment variable in the Render dashboard and trigger a redeploy. No code changes needed.

---

## Expected quality improvement

| Stage | Sample output for "Please review the attached document." |
|---|---|
| Base model + prompting | "check this doc out when u get a chance" |
| After fine-tuning | "yo peep this doc real quick" |

Fine-tuning makes the output more consistent in style and less likely to fall back to semi-formal phrasing on unusual inputs.

---

## Common errors

| Error | Cause | Fix |
|---|---|---|
| `CUDA out of memory` | Batch size too large | Set `--batch_size 2` and `--grad_accum 8` |
| `401` from HuggingFace | Token not logged in | Run `login("hf_xxx")` in Colab before training |
| Model not found on Hub | Wrong `--hub_model_id` | Check spelling — it must match your HF username exactly |
| `ModuleNotFoundError: unsloth` | Install cell not run | Re-run the `!pip install` cell |
| Colab session disconnects | Free tier time limit (12 hours) | Reconnect and resume — checkpoint is saved every 100 steps |
