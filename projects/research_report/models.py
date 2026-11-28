"""Input schema. Bibliographic facts and their verification live in `source`; anything written
by a person or an AI about the paper lives in `analysis` and is labelled with its author."""

from __future__ import annotations

import re
from datetime import date
from typing import Literal

from pydantic import BaseModel, Field, HttpUrl, field_validator, model_validator

ALLOWED_HOSTS = (
    "arxiv.org",
    "openreview.net",
    "aclanthology.org",
    "proceedings.neurips.cc",
    "proceedings.mlr.press",
    "huggingface.co",
    "paperswithcode.com",
    "doi.org",
)


class Verification(BaseModel):
    status: Literal["verified", "unverified"] = "unverified"
    checked_on: date | None = None
    checked_against: str | None = None  # e.g. "arXiv abstract page"
    notes: str | None = None

    @model_validator(mode="after")
    def verified_needs_evidence(self) -> Verification:
        if self.status == "verified" and not (self.checked_on and self.checked_against):
            raise ValueError("A 'verified' source needs checked_on and checked_against")
        return self


class Source(BaseModel):
    title: str = Field(min_length=3)
    authors: list[str] = Field(min_length=1)
    year: int
    venue: str | None = None
    url: HttpUrl
    arxiv_id: str | None = None
    reported_results: list[str] = Field(default_factory=list)  # quoted exactly from the paper
    verification: Verification = Field(default_factory=Verification)

    @field_validator("year")
    @classmethod
    def plausible_year(cls, v: int) -> int:
        if not 1950 <= v <= date.today().year:
            raise ValueError(f"Implausible publication year {v}")
        return v

    @field_validator("arxiv_id")
    @classmethod
    def arxiv_format(cls, v: str | None) -> str | None:
        if v and not re.fullmatch(r"\d{4}\.\d{4,5}(v\d+)?", v):
            raise ValueError(f"Malformed arXiv id '{v}' (expected e.g. 1706.03762)")
        return v

    @field_validator("url")
    @classmethod
    def credible_host(cls, v: HttpUrl) -> HttpUrl:
        host = v.host or ""
        if not any(host == h or host.endswith("." + h) for h in ALLOWED_HOSTS):
            raise ValueError(f"URL host '{host}' is not in the credible-source allow-list")
        return v


class Analysis(BaseModel):
    method: str
    datasets: list[str] = Field(default_factory=list)
    summary: str
    limitations: list[str] = Field(default_factory=list)
    criteria: dict[str, str] = Field(default_factory=dict)  # comparison criterion -> note
    written_by: Literal["human", "ai", "ai-reviewed-by-human"]


class Paper(BaseModel):
    id: str = Field(pattern=r"^[\w\-]{1,40}$")
    source: Source
    analysis: Analysis


class ResearchInput(BaseModel):
    topic: str
    question: str
    criteria: list[str] = Field(min_length=1)
    papers: list[Paper] = Field(min_length=1)
    opportunities: list[str] = Field(default_factory=list)
    opportunities_written_by: Literal["human", "ai", "ai-reviewed-by-human"] = "human"

    @model_validator(mode="after")
    def unique_ids(self) -> ResearchInput:
        ids = [p.id for p in self.papers]
        if len(ids) != len(set(ids)):
            raise ValueError("Paper ids must be unique")
        return self
