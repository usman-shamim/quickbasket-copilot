"""Settings and chat model for the QuickBasket copilot."""

from __future__ import annotations

import os

from dotenv import load_dotenv
from langchain.chat_models import init_chat_model
from langchain_core.rate_limiters import InMemoryRateLimiter


def _env() -> os._Environ[str]:
    load_dotenv()
    return os.environ


def store_today() -> str:
    """Return the store's date as text, like '2026-12-21'."""
    value = (_env().get("STORE_TODAY") or "").strip()
    return value or "2026-12-21"


def get_model():
    """Build the chat model named in MODEL, with retries and a rate limiter."""
    env = _env()
    model_name = (env.get("MODEL") or "").strip()
    if not model_name:
        raise RuntimeError(
            "MODEL is missing. Set it in .env, for example openai:gpt-4.1-mini."
        )
    api_key = (env.get("OPENAI_API_KEY") or "").strip()
    if not api_key:
        raise RuntimeError("OPENAI_API_KEY is missing. Set your OpenAI key in .env.")
    try:
        rpm = float((env.get("REQUESTS_PER_MINUTE") or "6").strip())
    except ValueError as exc:
        raise RuntimeError("REQUESTS_PER_MINUTE must be a number.") from exc
    if rpm <= 0:
        raise RuntimeError("REQUESTS_PER_MINUTE must be greater than 0.")
    rate_limiter = InMemoryRateLimiter(
        requests_per_second=rpm / 60.0,
        check_every_n_seconds=0.1,
        max_bucket_size=1,
    )
    return init_chat_model(
        model_name,
        api_key=api_key,
        max_retries=3,
        rate_limiter=rate_limiter,
    )


def _reply_text(reply) -> str:
    content = getattr(reply, "content", reply)
    if isinstance(content, list):
        parts = []
        for block in content:
            if isinstance(block, dict):
                parts.append(str(block.get("text", "")))
            else:
                parts.append(str(block))
        return "".join(parts)
    return str(content)


def main() -> None:
    model = get_model()
    reply = model.invoke("Reply with a short hello for the QuickBasket support check.")
    print(_reply_text(reply))


if __name__ == "__main__":
    main()
