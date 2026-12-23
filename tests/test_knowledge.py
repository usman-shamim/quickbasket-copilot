from pathlib import Path

import pytest
from langchain_core.documents import Document

from copilot.knowledge import load_help_pages, split_pages


def test_K1_only_help_pages_loaded(tmp_path: Path) -> None:
    for name, title in [("b.md", "Delivery"), ("a.md", "واپسی")]:
        (tmp_path / name).write_text(f"# {title}\n\nPage text.\n", encoding="utf-8")
    (tmp_path / "notes.txt").write_text("Exclude this", encoding="utf-8")

    pages = load_help_pages(tmp_path)

    assert [page.metadata for page in pages] == [
        {"file": "a.md", "title": "واپسی"}, {"file": "b.md", "title": "Delivery"}
    ]
    assert pages[0].page_content.startswith("# واپسی")
    assert load_help_pages(tmp_path / "missing") == []


def test_K2_chunks_keep_metadata_and_limit() -> None:
    body = "".join(f"جملہ {number:04d} " for number in range(180))
    page = Document(
        page_content=f"# Refunds\nIntroduction\n\n## Fresh items\n{body}\n\n## Other\nOther rules.",
        metadata={"file": "refunds.md", "title": "Refunds"},
    )

    intro, *fresh, other = split_pages([page])

    assert intro.page_content == "Introduction"
    assert intro.metadata["source"] == "Refunds"
    assert len(fresh) > 1
    assert all(len(chunk.page_content) <= 800 for chunk in fresh)
    assert all(chunk.metadata == {
        "file": "refunds.md", "title": "Refunds", "heading": "Fresh items",
        "source": "Refunds › Fresh items",
    } for chunk in fresh)
    assert fresh[1].page_content.startswith(fresh[0].page_content[-80:])
    assert other.page_content == "Other rules."
    assert other.metadata["source"] == "Refunds › Other"


def test_K2_small_limits_and_fenced_headings() -> None:
    page = Document(
        page_content="# FAQ\n## Examples\n```sh\n## example output\n```",
        metadata={"file": "faq.md", "title": "FAQ"},
    )

    chunks = split_pages([page], max_chars=5)

    assert all(chunk.metadata["heading"] == "Examples" for chunk in chunks)
    assert all(0 < len(chunk.page_content) <= 5 for chunk in chunks)
    with pytest.raises(ValueError, match="max_chars"):
        split_pages([page], max_chars=0)
