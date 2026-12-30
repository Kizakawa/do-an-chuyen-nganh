"""Truy vấn và tổng hợp tiến độ các Bài tập Tuần (Assignments) do giảng viên giao."""

from __future__ import annotations

from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import (
    Assignment,
    AssignmentProblem,
    GradingRun,
    HelpQuota,
    Problem,
    Submission,
)


def list_student_assignments(db: Session, student_id: int) -> list[dict[str, Any]]:
    """Trả về danh sách bài tập theo tuần (đã công bố) kèm trạng thái hoàn thành của sinh viên."""
    assignments = list(
        db.scalars(
            select(Assignment)
            .where(Assignment.is_published.is_(True))
            .order_by(Assignment.week_number.asc(), Assignment.id.asc())
        )
    )
    if not assignments:
        return []

    assignment_ids = [a.id for a in assignments]
    item_rows = list(
        db.scalars(
            select(AssignmentProblem)
            .where(AssignmentProblem.assignment_id.in_(assignment_ids))
            .order_by(AssignmentProblem.order_index.asc(), AssignmentProblem.problem_id.asc())
        )
    )
    problem_ids = {item.problem_id for item in item_rows}
    if not problem_ids:
        return [
            {
                "id": a.id,
                "slug": a.slug,
                "title": a.title,
                "description": a.description,
                "week_number": a.week_number,
                "mode": a.mode,
                "ai_policy_label": (
                    "Chế độ Kiểm tra · Tắt AI"
                    if a.mode == "exam" or a.max_hint_quota_override == 0
                    else (
                        f"Luyện tập · Tối đa {a.max_hint_quota_override} gợi ý/bài"
                        if a.max_hint_quota_override is not None
                        else "Luyện tập · Tối đa 3 gợi ý/bài"
                    )
                ),
                "max_hint_quota_override": a.max_hint_quota_override,
                "due_at": a.due_at.isoformat() if a.due_at else None,
                "resource_url": a.resource_url,
                "solved_count": 0,
                "total_count": 0,
                "earned_points": 0,
                "max_points": 0,
                "completion_pct": 0,
                "problems": [],
            }
            for a in assignments
        ]

    problems_map = {
        p.id: p for p in db.scalars(select(Problem).where(Problem.id.in_(problem_ids)))
    }

    solved_problem_ids = set(
        db.scalars(
            select(GradingRun.problem_id)
            .join(Submission, Submission.id == GradingRun.submission_id)
            .where(
                Submission.student_id == student_id,
                GradingRun.problem_id.in_(problem_ids),
                GradingRun.status == "completed",
                GradingRun.all_passed.is_(True),
            )
            .distinct()
        )
    )
    attempted_problem_ids = set(
        db.scalars(
            select(Submission.problem_id)
            .where(
                Submission.student_id == student_id,
                Submission.problem_id.in_(problem_ids),
            )
            .distinct()
        )
    )
    hints_map = dict(
        db.execute(
            select(HelpQuota.problem_id, HelpQuota.used_count).where(
                HelpQuota.student_id == student_id,
                HelpQuota.problem_id.in_(problem_ids),
            )
        ).all()
    )

    items_by_assignment: dict[int, list[AssignmentProblem]] = {}
    for item in item_rows:
        items_by_assignment.setdefault(item.assignment_id, []).append(item)

    output: list[dict[str, Any]] = []
    for a in assignments:
        linked_items = items_by_assignment.get(a.id, [])
        entries: list[dict[str, Any]] = []
        solved_count = 0
        earned_points = 0
        max_points = 0

        for item in linked_items:
            p = problems_map.get(item.problem_id)
            if p is None or not p.is_published:
                continue
            max_points += item.points
            is_solved = p.id in solved_problem_ids
            is_attempted = p.id in attempted_problem_ids
            if is_solved:
                solved_count += 1
                earned_points += item.points
                status_key = "solved"
                status_label = "Đã đạt"
            elif is_attempted:
                status_key = "attempted"
                status_label = "Đang làm"
            else:
                status_key = "not_started"
                status_label = "Chưa làm"
            entries.append(
                {
                    "problem_id": p.id,
                    "slug": p.slug,
                    "source_key": p.source_key,
                    "title": p.title,
                    "difficulty_level": p.difficulty_level,
                    "exercise_type": p.exercise_type,
                    "io_mode": p.io_mode,
                    "points": item.points,
                    "hints_used": int(hints_map.get(p.id, 0)),
                    "status": status_key,
                    "status_label": status_label,
                }
            )

        total_count = len(entries)
        completion_pct = round((solved_count / total_count) * 100) if total_count else 0
        if a.mode == "exam" or a.max_hint_quota_override == 0:
            ai_policy_label = "Chế độ Kiểm tra · Tắt AI"
        elif a.max_hint_quota_override is not None:
            ai_policy_label = f"Luyện tập · Tối đa {a.max_hint_quota_override} gợi ý/bài"
        else:
            ai_policy_label = "Luyện tập · Tối đa 3 gợi ý/bài"

        output.append(
            {
                "id": a.id,
                "slug": a.slug,
                "title": a.title,
                "description": a.description,
                "week_number": a.week_number,
                "mode": a.mode,
                "ai_policy_label": ai_policy_label,
                "max_hint_quota_override": a.max_hint_quota_override,
                "due_at": a.due_at.isoformat() if a.due_at else None,
                "resource_url": a.resource_url,
                "solved_count": solved_count,
                "total_count": total_count,
                "earned_points": earned_points,
                "max_points": max_points,
                "completion_pct": completion_pct,
                "problems": entries,
            }
        )
    return output
