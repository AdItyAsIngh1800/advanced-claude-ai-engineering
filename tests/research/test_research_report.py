"""Tests for the research report generator: schema validation and verified/unverified separation."""

from __future__ import annotations

from pathlib import Path

import pytest
from pydantic import ValidationError

from projects.research_report.models import ResearchInput, Source
from projects.research_report.report import load, render

EXAMPLE = (
    Path(__file__).resolve().parents[2]
    / "projects"
    / "research_report"
    / "examples"
    / "rag_retrieval.yaml"
)


@pytest.fixture(scope="module")
def report() -> str:
    return render(load(EXAMPLE))


def test_report_has_all_sections(report):
    for heading in [
        "## Research overview",
        "## Comparison table",
        "## Paper summaries",
        "## Methodology comparison",
        "## Technical limitations",
        "## Research opportunities",
        "## References (verified)",
    ]:
        assert heading in report


def test_unverified_sources_are_separated(report):
    verified, unverified = report.split("## Unverified sources")
    refs = verified.split("## References (verified)")[1]
    assert "Attention Is All You Need" in refs
    assert "Retrieval-Augmented Generation" not in refs
    assert "Retrieval-Augmented Generation" in unverified
    assert "Sources verified: 2/3" in report


def test_ai_text_is_labelled(report):
    assert "_(AI-generated — verify before use)_" in report
    assert "_(AI-generated, reviewed by a human)_" in report


def _source(**overrides) -> dict:
    base = {
        "title": "A paper",
        "authors": ["A. Author"],
        "year": 2020,
        "url": "https://arxiv.org/abs/2001.00001",
    }
    return {**base, **overrides}


@pytest.mark.parametrize(
    "bad",
    [
        {"year": 1800},
        {"year": 2999},
        {"arxiv_id": "abc"},
        {"url": "https://random-blog.example/x"},
        {"verification": {"status": "verified"}},  # verified without evidence
        {"authors": []},
    ],
)
def test_source_validation_rejects_bad_metadata(bad):
    with pytest.raises(ValidationError):
        Source(**_source(**bad))


def test_duplicate_paper_ids_rejected():
    data = load(EXAMPLE).model_dump(mode="json")
    data["papers"].append(data["papers"][0])
    with pytest.raises(ValidationError, match="unique"):
        ResearchInput.model_validate(data)
