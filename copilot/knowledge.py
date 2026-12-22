"""Load QuickBasket help pages and prepare text for retrieval."""

from __future__ import annotations

import re
from collections.abc import Iterator, Sequence
from pathlib import Path
from typing import TypedDict

from langchain_core.documents import Document
from pinecone import Index, PineconeError

_HEADING = re.compile(r"^ {0,3}(#{1,2})(?:[ \t]+)(.+?)\s*$")
_FENCE = re.compile(r"^ {0,3}(`{3,}|~{3,})(.*)$")
HELP_NAMESPACE = "quickbasket-help"
_HELP_ID_PREFIX = "qb-help:"
_DOCUMENT_BATCH_SIZE = 96


def _headings(lines: Sequence[str]) -> Iterator[tuple[int, int, str]]:
    fence = ""
    for position, line in enumerate(lines):
        marker = _FENCE.match(line)
        if marker:
            run, rest = marker.groups()
            if not fence:
                fence = run
            elif run.startswith(fence) and not rest.strip():
                fence = ""
        if fence or marker:
            continue
        heading = _HEADING.match(line)
        if heading:
            marks, label = heading.groups()
            title = re.sub(r"[ \t]+#+$", "", label).strip()
            if title:
                yield position, len(marks), title


def load_help_pages(folder: str | Path = "data/help") -> list[Document]:
    """Load one document per help Markdown file, in filename order."""
    pages = []
    for path in sorted(Path(folder).glob("*.md")):
        if not path.is_file():
            continue
        content = path.read_text(encoding="utf-8-sig")
        title = next(
            (label for _, level, label in _headings(content.splitlines()) if level == 1),
            path.stem,
        )
        pages.append(Document(page_content=content, metadata={"file": path.name, "title": title}))
    return pages


def _sections(content: str) -> Iterator[tuple[str, str]]:
    lines = content.splitlines()
    start = 0
    heading = ""
    for position, level, label in _headings(lines):
        if level == 1 and not any(line.strip() for line in lines[:position]):
            start = position + 1
        elif level == 2:
            yield heading, "\n".join(lines[start:position]).strip()
            start, heading = position + 1, label
    yield heading, "\n".join(lines[start:]).strip()


def _windows(text: str, max_chars: int) -> Iterator[str]:
    overlap = min(80, max_chars // 10)
    for start in range(0, len(text), max_chars - overlap):
        end = start + max_chars
        yield text[start:end]
        if end >= len(text):
            break


def split_pages(pages: Sequence[Document], max_chars: int = 800) -> list[Document]:
    """Split by section and size while preserving each chunk's source."""
    if max_chars < 1:
        raise ValueError("max_chars must be positive")
    chunks = []
    for page in pages:
        title = page.metadata["title"]
        for heading, text in _sections(page.page_content):
            source = f"{title} › {heading}" if heading else title
            metadata = {**page.metadata, "heading": heading, "source": source}
            chunks.extend(
                Document(page_content=chunk, metadata=metadata.copy())
                for chunk in _windows(text, max_chars)
            )
    return chunks


def build_index(
    index: Index, namespace: str = HELP_NAMESPACE, folder: str | Path = "data/help"
) -> dict[str, int]:
    """Refresh the help documents while retaining other index data."""
    pages = load_help_pages(folder)
    records: list[dict[str, str]] = []
    for page in pages:
        for number, chunk in enumerate(split_pages([page])):
            records.append({
                "_id": f"{_HELP_ID_PREFIX}{page.metadata['file']}:{number}",
                "chunk_text": chunk.page_content,
                **chunk.metadata,
            })
    if not records:
        raise ValueError("No help chunks found. Check the help pages folder.")

    existing = {
        record._id for record in index.documents.list(namespace=namespace, prefix=_HELP_ID_PREFIX)
        if record._id.startswith(_HELP_ID_PREFIX)
    }
    for start in range(0, len(records), _DOCUMENT_BATCH_SIZE):
        index.documents.upsert(namespace=namespace, documents=records[start:start + _DOCUMENT_BATCH_SIZE])
    stale = sorted(existing - {record["_id"] for record in records})
    for start in range(0, len(stale), _DOCUMENT_BATCH_SIZE):
        index.documents.delete(namespace=namespace, ids=stale[start:start + _DOCUMENT_BATCH_SIZE])
    return {"pages": len(pages), "chunks": len(records)}


class HelpHit(TypedDict):
    text: str
    source: str
    file: str
    score: float


class HelpResult(TypedDict):
    found: bool
    results: list[HelpHit]
    error: str | None


class HelpSearch:
    """Retrieve cited help chunks using the same Pinecone field as ingestion."""

    def __init__(self, index: Index, namespace: str = HELP_NAMESPACE, min_score: float = 0.6) -> None:
        self._index = index
        self._namespace = namespace
        self._min_score = min_score

    def search(self, query: str) -> HelpResult:
        if not query.strip():
            return {"found": False, "results": [], "error": None}
        try:
            response = self._index.documents.search(
                namespace=self._namespace,
                top_k=3,
                score_by=[{"type": "embed", "fields": ["chunk_text"], "query": query}],
                include_fields=["chunk_text", "source", "file"],
            )
        except PineconeError:
            return {"found": False, "results": [], "error": "Help center search is unavailable."}

        results: list[HelpHit] = [
            {"text": match.chunk_text, "source": match.source, "file": match.file, "score": match._score}
            for match in response.matches
        ]
        results.sort(key=lambda item: item["score"], reverse=True)
        if not results or results[0]["score"] < self._min_score:
            return {"found": False, "results": [], "error": None}
        return {"found": True, "results": results[:3], "error": None}
