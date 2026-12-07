"""Lesson sequencing and classroom assignment planning."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Iterable


@dataclass(frozen=True)
class LessonActivity:
    activity_id: str
    title: str
    game_slug: str
    estimated_minutes: int
    objective: str
    difficulty: str = "intermediate"


@dataclass(frozen=True)
class LessonPlan:
    title: str
    grade_band: str
    activities: tuple[LessonActivity, ...]
    total_minutes: int
    learning_objectives: tuple[str, ...]


def build_lesson(title: str, grade_band: str, activities: Iterable[LessonActivity],
                 time_limit: int = 45) -> LessonPlan:
    items = tuple(activities)
    if not title.strip():
        raise ValueError("lesson title is required")
    if not items:
        raise ValueError("lesson must contain at least one activity")
    if len({item.activity_id for item in items}) != len(items):
        raise ValueError("activity identifiers must be unique")
    if any(item.estimated_minutes <= 0 for item in items):
        raise ValueError("activity duration must be positive")
    total = sum(item.estimated_minutes for item in items)
    if total > time_limit:
        raise ValueError("lesson exceeds the available time")
    objectives = tuple(dict.fromkeys(item.objective.strip() for item in items if item.objective.strip()))
    if not objectives:
        raise ValueError("at least one learning objective is required")
    return LessonPlan(title.strip(), grade_band.strip(), items, total, objectives)


def distribute_assignments(student_ids: Iterable[str], assignment_ids: Iterable[str]) -> dict[str, list[str]]:
    students = list(dict.fromkeys(str(value) for value in student_ids if str(value)))
    assignments = list(dict.fromkeys(str(value) for value in assignment_ids if str(value)))
    if not students:
        return {}
    return {student: assignments[:] for student in students}


def completion_summary(roster: Iterable[str], completed: Iterable[tuple[str, str]]) -> dict:
    students = set(roster)
    records = {(student, assignment) for student, assignment in completed if student in students}
    assignment_ids = {assignment for _, assignment in records}
    per_student = {
        student: sum(1 for user, _ in records if user == student)
        for student in sorted(students)
    }
    total_possible = len(students) * len(assignment_ids)
    return {
        "students": len(students),
        "assignments": len(assignment_ids),
        "completed": len(records),
        "completion_rate": round(len(records) / total_possible, 4) if total_possible else 0.0,
        "per_student": per_student,
    }
