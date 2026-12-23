"""Settings and chat model for the QuickBasket copilot."""

from __future__ import annotations

import argparse
import os
import sys

from dotenv import load_dotenv
from langchain.chat_models import init_chat_model
from langchain_core.rate_limiters import InMemoryRateLimiter
from pinecone import Index, Pinecone, PineconeError


def _env() -> os._Environ[str]:
    load_dotenv()
    return os.environ


def store_today() -> str:
    """Return the store's date as text, like '2026-12-21'."""
    value = (_env().get("STORE_TODAY") or "").strip()
    return value or "2026-12-21"


def get_vector_client() -> Pinecone:
    """Build the Pinecone client using the backend's API key."""
    api_key = (_env().get("PINECONE_API_KEY") or "").strip()
    if not api_key:
        raise RuntimeError("PINECONE_API_KEY is missing. Set it in .env.")
    return Pinecone(api_key=api_key)


def pinecone_index_name() -> str:
    """Return the configured Pinecone index name."""
    return (_env().get("PINECONE_INDEX") or "").strip() or "qb"


def get_pinecone_index() -> Index:
    """Open the configured Pinecone index for help retrieval."""
    return get_vector_client().index(name=pinecone_index_name())


def embedding_model() -> str:
    """Return the hosted Pinecone embedding model required by the qb index."""
    model = (_env().get("EMBEDDING_MODEL") or "llama-text-embed-v2").strip()
    if model != "llama-text-embed-v2":
        raise ValueError("EMBEDDING_MODEL must be llama-text-embed-v2.")
    return model


def embedding_dim() -> int:
    """Return the required dimension for the hosted Pinecone embedding model."""
    try:
        dimension = int((_env().get("EMBEDDING_DIM") or "1024").strip())
    except ValueError as exc:
        raise ValueError("EMBEDDING_DIM must be 1024.") from exc
    if dimension != 1024:
        raise ValueError("EMBEDDING_DIM must be 1024.")
    return dimension


def help_min_score() -> float:
    """Return the minimum score required to use the help search results."""
    score = float((_env().get("MIN_SCORE") or "0.34").strip())
    if not 0 <= score <= 1:
        raise ValueError("MIN_SCORE must be between 0 and 1.")
    return score


def _check_pinecone() -> int:
    try:
        model = embedding_model()
        dimension = embedding_dim()
        stats = get_pinecone_index().describe_index_stats()
    except (PineconeError, ValueError) as exc:
        print(f"Pinecone check failed ({type(exc).__name__}). Check the key and index name.", file=sys.stderr)
        return 1
    except RuntimeError as exc:
        print(str(exc), file=sys.stderr)
        return 1
    if stats.dimension != dimension:
        print(f"Pinecone check failed: index dimension is {stats.dimension}, expected {dimension}.", file=sys.stderr)
        return 1
    print(f"Pinecone OK: {pinecone_index_name()} · {model} · {dimension} dimensions · {stats.total_vector_count} vectors")
    return 0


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


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Check QuickBasket service connections.")
    parser.add_argument("service", nargs="?", choices=["pinecone"])
    if parser.parse_args(argv).service == "pinecone":
        return _check_pinecone()
    model = get_model()
    reply = model.invoke("Reply with a short hello for the QuickBasket support check.")
    print(_reply_text(reply))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
