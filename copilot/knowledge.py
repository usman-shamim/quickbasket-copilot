"""Load QuickBasket help pages and prepare text for retrieval."""

from __future__ import annotations

import re
from collections.abc import Iterator, Sequence
from pathlib import Path

from langchain_core.documents import Document

_HEADING = re.compile(r"^ {0,3}(#{1,2})(?:[ \t]+)(.+?)\s*$")
_FENCE = re.compile(r"^ {0,3}(`{3,}|~{3,})(.*)$")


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
