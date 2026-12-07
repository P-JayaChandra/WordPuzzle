"""Community content review workflow with deterministic risk signals."""
from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
from typing import Iterable
import re


class ReviewStatus(str, Enum):
    PENDING = "pending"
    APPROVED = "approved"
    REJECTED = "rejected"
    NEEDS_EDIT = "needs_edit"


@dataclass(frozen=True)
class ReviewDecision:
    status: ReviewStatus
    score: int
    reasons: tuple[str, ...]


@dataclass
class ContentReport:
    report_id: str
    content_id: str
    reporter_id: str
    reason: str
    created_at: str
    status: str = "open"


def assess_puzzle_text(title: str, description: str, answers: Iterable[str]) -> ReviewDecision:
    """Flag obvious quality and abuse indicators; this is triage, not a safety classifier."""
    reasons: list[str] = []
    score = 0
    try:
        answer_list = list(answers)
    except TypeError:
        answer_list = []
        reasons_invalid_answers = True
    else:
        reasons_invalid_answers = False
    fields = [title, description, *answer_list]
    combined = " ".join(str(value) for value in fields)
    if not isinstance(title, str) or not title.strip():
        score += 30
        reasons.append("missing_title")
    if reasons_invalid_answers:
        score += 10
        reasons.append("invalid_answers")
    if not isinstance(description, str):
        score += 10
        reasons.append("invalid_description")
        description = str(description)
    if len(description) > 500:
        score += 10
        reasons.append("description_too_long")
    if re.search(r"https?://|www\.", combined, re.IGNORECASE):
        score += 20
        reasons.append("external_link")
    if re.search(r"(.)\1{9,}", combined):
        score += 15
        reasons.append("repeated_character_spam")
    if len(combined) > 5000:
        score += 20
        reasons.append("excessive_text")
    if len(set(str(word).casefold() for word in answer_list)) < len(answer_list):
        score += 5
        reasons.append("duplicate_answers")
    if score >= 40:
        status = ReviewStatus.NEEDS_EDIT
    elif score >= 20:
        status = ReviewStatus.PENDING
    else:
        status = ReviewStatus.APPROVED
    return ReviewDecision(status, min(100, score), tuple(reasons))


def prioritize_reports(reports: Iterable[ContentReport]) -> list[ContentReport]:
    weights = {"harassment": 5, "personal_information": 5, "copyright": 3,
               "spam": 2, "other": 1}
    return sorted(
        (report for report in reports if report.status == "open"),
        key=lambda report: (-weights.get(report.reason, 1), report.created_at, report.report_id),
    )


def resolve_report(report: ContentReport, decision: str) -> ContentReport:
    allowed = {"actioned", "dismissed", "duplicate"}
    if decision not in allowed:
        raise ValueError("unsupported report resolution")
    if report.status != "open":
        raise ValueError("only open reports can be resolved")
    report.status = decision
    return report
