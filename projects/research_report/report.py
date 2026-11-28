"""Render a Markdown research report.

    python -m projects.research_report.report projects/research_report/examples/rag_retrieval.yaml

Sections: overview, comparison table, paper summaries, methodology comparison, limitations,
research opportunities, references. Verified and unverified sources are listed separately,
and every AI-written passage is labelled.
"""

from __future__ import annotations

import sys
from datetime import date
from pathlib import Path

import yaml

from projects.research_report.models import Paper, ResearchInput

LABEL = {
    "human": "",
    "ai": " _(AI-generated — verify before use)_",
    "ai-reviewed-by-human": " _(AI-generated, reviewed by a human)_",
}


def _flag(p: Paper) -> str:
    return "✅ verified" if p.source.verification.status == "verified" else "⚠️ unverified"


def _cell(text: str) -> str:
    return text.replace("|", "\\|").replace("\n", " ")


def render(data: ResearchInput) -> str:
    papers = sorted(data.papers, key=lambda p: (p.source.year, p.id))
    verified = [p for p in papers if p.source.verification.status == "verified"]
    unverified = [p for p in papers if p not in verified]
    out = [
        f"# Research report: {data.topic}",
        f"_Generated {date.today().isoformat()}. Sources verified: {len(verified)}/{len(papers)}._",
        "",
        "## Research overview",
        f"**Question:** {data.question}",
        "",
        f"**Comparison criteria:** {', '.join(data.criteria)}",
        "",
        "## Comparison table",
        "| Paper | Year | Method | Dataset | Reported results | Limitations | Source |",
        "|---|---|---|---|---|---|---|",
    ]
    for p in papers:
        out.append(
            "| "
            + " | ".join(
                [
                    _cell(p.source.title),
                    str(p.source.year),
                    _cell(p.analysis.method),
                    _cell(", ".join(p.analysis.datasets) or "—"),
                    _cell("; ".join(p.source.reported_results) or "—"),
                    _cell("; ".join(p.analysis.limitations) or "—"),
                    _flag(p),
                ]
            )
            + " |"
        )

    out += ["", "## Paper summaries"]
    for p in papers:
        out += [
            f"### {p.source.title} ({p.source.year})",
            f"{p.analysis.summary}{LABEL[p.analysis.written_by]}",
            "",
        ]

    out += [
        "## Methodology comparison",
        "| Criterion | " + " | ".join(p.id for p in papers) + " |",
        "|---|" + "---|" * len(papers),
    ]
    for criterion in data.criteria:
        out.append(
            f"| {criterion} | "
            + " | ".join(_cell(p.analysis.criteria.get(criterion, "—")) for p in papers)
            + " |"
        )

    out += ["", "## Technical limitations"]
    for p in papers:
        for lim in p.analysis.limitations:
            out.append(f"- **{p.id}:** {lim}{LABEL[p.analysis.written_by]}")

    out += ["", "## Research opportunities"]
    out += [f"- {o}{LABEL[data.opportunities_written_by]}" for o in data.opportunities] or [
        "- None listed."
    ]

    out += ["", "## References (verified)"]
    out += [_reference(p) for p in verified] or ["_None verified yet._"]
    if unverified:
        out += ["", "## Unverified sources — do not cite until checked"]
        out += [_reference(p) for p in unverified]
    return "\n".join(out) + "\n"


def _reference(p: Paper) -> str:
    s, v = p.source, p.source.verification
    authors = ", ".join(s.authors[:3]) + (" et al." if len(s.authors) > 3 else "")
    venue = f" {s.venue}." if s.venue else ""
    check = (
        f" (checked {v.checked_on} against {v.checked_against})" if v.status == "verified" else ""
    )
    return f"- {authors} ({s.year}). *{s.title}*.{venue} {s.url}{check}"


def load(path: str | Path) -> ResearchInput:
    return ResearchInput.model_validate(yaml.safe_load(Path(path).read_text()))


def main() -> None:  # pragma: no cover - CLI
    src = Path(sys.argv[1])
    out = Path(sys.argv[2]) if len(sys.argv) > 2 else Path("reports") / f"{src.stem}_report.md"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(render(load(src)))
    print(f"Wrote {out}")


if __name__ == "__main__":
    main()
