import os
import asyncio
import logging
from huggingface_hub import AsyncInferenceClient
from app.utils.prompt_builder import build_system_prompt

logger = logging.getLogger(__name__)

# Switch this to your fine-tuned model ID after training, e.g.:
# "your-hf-username/slangit-qwen2.5-3b-lora"
MODEL_ID = os.environ.get("HF_MODEL_ID", "Qwen/Qwen2.5-3B-Instruct")
HF_TOKEN = os.environ.get("HF_TOKEN", "")

_client: AsyncInferenceClient | None = None


def get_client() -> AsyncInferenceClient:
    global _client
    if _client is None:
        _client = AsyncInferenceClient(
            model=MODEL_ID,
            token=HF_TOKEN or None,
        )
    return _client


async def rewrite_single(text: str, mode: str) -> str:
    client = get_client()
    try:
        response = await client.chat_completion(
            messages=[
                {"role": "system", "content": build_system_prompt(mode)},
                {"role": "user", "content": text},
            ],
            max_tokens=220,
            temperature=0.75,
            top_p=0.92,
            repetition_penalty=1.1,
        )
        result = response.choices[0].message.content
        return result.strip() if result else text
    except Exception as e:
        logger.warning("LLM call failed for text=%r: %s", text[:60], e)
        return text  # graceful fallback — return original


async def rewrite_batch(texts: list[str], mode: str) -> list[str]:
    """Run all rewrites concurrently, fall back to original on any error."""
    tasks = [rewrite_single(t, mode) for t in texts]
    results = await asyncio.gather(*tasks, return_exceptions=True)
    return [
        r if isinstance(r, str) else texts[i]
        for i, r in enumerate(results)
    ]
