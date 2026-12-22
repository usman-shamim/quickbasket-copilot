from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock

from pinecone import ServiceError

from copilot import cli
from copilot.knowledge import HelpSearch, build_index


def test_K5_rebuild_is_repeatable_and_removes_stale_ids(tmp_path: Path) -> None:
    (tmp_path / "help.md").write_text("# Help\n## Returns\nSome useful text.", encoding="utf-8")
    index = Mock()
    index.documents.list.return_value = [SimpleNamespace(_id="qb-help:old.md:0"), SimpleNamespace(_id="unrelated")]

    assert build_index(index, folder=tmp_path) == {"pages": 1, "chunks": 1}
    assert build_index(index, folder=tmp_path) == {"pages": 1, "chunks": 1}

    first, second = index.documents.upsert.call_args_list
    assert first == second
    assert first.kwargs["documents"] == [{
        "_id": "qb-help:help.md:0", "chunk_text": "Some useful text.",
        "file": "help.md", "title": "Help", "heading": "Returns", "source": "Help › Returns",
    }]
    assert index.documents.delete.call_args.kwargs["ids"] == ["qb-help:old.md:0"]


def test_K6_and_K7_search_returns_sources_and_applies_cutoff() -> None:
    index = Mock()
    index.documents.search.return_value.matches = [
        SimpleNamespace(_score=0.72, chunk_text="Useful text", source="Help › Returns", file="help.md"),
        SimpleNamespace(_score=0.81, chunk_text="Best text", source="Help › Delivery", file="delivery.md"),
    ]

    result = HelpSearch(index, min_score=0.8).search("How do I return this?")

    assert result["found"] is True
    assert [hit["file"] for hit in result["results"]] == ["delivery.md", "help.md"]
    assert index.documents.search.call_args.kwargs["top_k"] == 3
    assert HelpSearch(index, min_score=0.82).search("Unrelated") == {
        "found": False, "results": [], "error": None,
    }


def test_K8_service_error_returns_generic_message() -> None:
    index = Mock()
    index.documents.search.side_effect = ServiceError(message="internal diagnostics")

    assert HelpSearch(index).search("Where can I get help?") == {
        "found": False, "results": [], "error": "Help center search is unavailable.",
    }


def test_K5_rebuild_command_reports_totals(monkeypatch, capsys) -> None:
    index = Mock()
    index.documents.list.return_value = []
    from contextlib import nullcontext

    monkeypatch.setattr(cli, "get_pinecone_index", lambda: nullcontext(index))

    assert cli.main(["rebuild-index"]) == 0
    assert "20 pages, 53 chunks" in capsys.readouterr().out
    assert len(index.documents.upsert.call_args.kwargs["documents"]) == 53
