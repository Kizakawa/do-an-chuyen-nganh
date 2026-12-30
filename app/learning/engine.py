"""Động cơ định vị trình độ (L1->L4), đo mức độ thành thạo chủ đề và đề xuất lộ trình học tập."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from typing import Any

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.learning.curriculum import (
    CONCEPT_MODULES,
    EXERCISE_TYPE_DEFINITIONS,
    LEVEL_DEFINITIONS,
    LEVEL_ORDER,
    PLACEMENT_QUESTIONS,
    TOPIC_DEFINITIONS,
)
from app.models import (
    ConceptAttempt,
    GradingRun,
    HelpQuota,
    PlacementAttempt,
    Problem,
    Submission,
    TestResult,
)


@dataclass(frozen=True)
class ProblemMetaRecord:
    id: int
    slug: str
    source_key: str
    title: str
    function_signature: str
    difficulty_level: str
    exercise_type: str
    topic_slug: str
    bloom_level: str
    xp_reward: int
    estimated_minutes: int
    curriculum_order: int


@dataclass(frozen=True)
class ProblemActivityRecord:
    problem_id: int
    submission_count: int
    completed_run_count: int
    solved: bool
    best_passed_count: int
    expected_test_count: int
    hints_used: int


@dataclass(frozen=True)
class PlacementSummaryRecord:
    id: int
    total_score: int
    max_score: int
    assessed_level: str
    topic_scores: dict[str, int]
    created_at: datetime | None


@dataclass(frozen=True)
class ConceptModuleStatusRecord:
    module_key: str
    difficulty_level: str
    topic_slug: str
    best_score: int
    max_score: int
    passed: bool
    attempts: int


def evaluate_placement_answers(answers: dict[str, str]) -> dict[str, Any]:
    """Chấm bài đánh giá đầu vào 8 câu (L1->L4), phân tích điểm theo chủ đề và định vị trình độ."""
    normalized = {k.strip(): str(v).strip().upper() for k, v in answers.items()}
    total_score = 0
    max_score = len(PLACEMENT_QUESTIONS)

    level_correct: dict[str, int] = {lvl: 0 for lvl in LEVEL_ORDER}
    level_total: dict[str, int] = {lvl: 0 for lvl in LEVEL_ORDER}
    topic_correct: dict[str, int] = {}
    topic_total: dict[str, int] = {}
    review_items: list[dict[str, Any]] = []

    for q in PLACEMENT_QUESTIONS:
        qid = q["id"]
        chosen = normalized.get(qid, "")
        correct = q["correct_option"]
        is_correct = chosen == correct
        lvl = q["difficulty_level"]
        topic = q["topic_slug"]

        level_total[lvl] = level_total.get(lvl, 0) + 1
        topic_total[topic] = topic_total.get(topic, 0) + 1
        if is_correct:
            total_score += 1
            level_correct[lvl] = level_correct.get(lvl, 0) + 1
            topic_correct[topic] = topic_correct.get(topic, 0) + 1

        explanation = q["explanations"].get(
            chosen,
            f"Bạn chưa chọn phương án. Đáp án đúng là {correct}: {q['explanations'][correct]}",
        )
        review_items.append(
            {
                "question_id": qid,
                "difficulty_level": lvl,
                "topic_slug": topic,
                "prompt": q["prompt"],
                "chosen_option": chosen or None,
                "correct_option": correct,
                "is_correct": is_correct,
                "explanation": explanation,
                "correct_explanation": q["explanations"][correct],
            }
        )

    l1_ok = level_correct["L1"]
    l2_ok = level_correct["L2"]
    l3_ok = level_correct["L3"]
    l4_ok = level_correct["L4"]

    if total_score >= 7 and (l3_ok + l4_ok) >= 3:
        assessed_level = "L4"
    elif total_score >= 5 and (l1_ok + l2_ok) >= 3 and l3_ok >= 1:
        assessed_level = "L3"
    elif total_score >= 3 and l1_ok >= 1:
        assessed_level = "L2"
    else:
        assessed_level = "L1"

    topic_scores_pct: dict[str, int] = {}
    for topic, total in topic_total.items():
        topic_scores_pct[topic] = round((topic_correct.get(topic, 0) / total) * 100) if total else 0

    weakest_topics = [
        TOPIC_DEFINITIONS[slug]["name"]
        for slug, pct in sorted(topic_scores_pct.items(), key=lambda pair: pair[1])
        if pct < 75 and slug in TOPIC_DEFINITIONS
    ][:2]

    level_info = LEVEL_DEFINITIONS[assessed_level]
    if weakest_topics:
        summary_text = (
            f"Bạn trả lời đúng {total_score}/{max_score} câu khảo sát chẩn đoán. "
            f"Nhóm bài nên ưu tiên ôn tập trước là mức {assessed_level} ({level_info['name']}), "
            f"đặc biệt ở chủ đề: {', '.join(weakest_topics)}. "
            "(Khảo sát chỉ dùng để tham khảo & giúp giảng viên nắm mặt bằng lớp, KHÔNG khóa hay nhảy cấp bài tập.)"
        )
    else:
        summary_text = (
            f"Bạn trả lời đúng {total_score}/{max_score} câu khảo sát chẩn đoán. "
            f"Kiến thức nền khá vững — bạn có thể thử sức ngay từ nhóm bài mức {assessed_level} ({level_info['name']}) "
            "cùng các bài tập tuần do giảng viên giao."
        )

    return {
        "total_score": total_score,
        "max_score": max_score,
        "assessed_level": assessed_level,
        "level_name": level_info["name"],
        "topic_scores": topic_scores_pct,
        "level_breakdown": {
            lvl: {"correct": level_correct[lvl], "total": level_total[lvl]}
            for lvl in LEVEL_ORDER
        },
        "summary_text": summary_text,
        "review": review_items,
    }


def get_concept_module(module_key: str) -> dict[str, Any] | None:
    for module in CONCEPT_MODULES:
        if module["module_key"] == module_key:
            return module
    return None


def evaluate_concept_module(module_key: str, answers: dict[str, str]) -> dict[str, Any]:
    module = get_concept_module(module_key)
    if module is None:
        raise ValueError("concept_module_not_found")

    normalized = {k.strip(): str(v).strip().upper() for k, v in answers.items()}
    questions = module["questions"]
    score = 0
    max_score = len(questions)
    review_items: list[dict[str, Any]] = []

    for q in questions:
        qid = q["id"]
        chosen = normalized.get(qid, "")
        correct = q["correct_option"]
        is_correct = chosen == correct
        if is_correct:
            score += 1
        explanation = q["explanations"].get(
            chosen,
            f"Bạn chưa chọn phương án. Đáp án đúng là {correct}: {q['explanations'][correct]}",
        )
        review_items.append(
            {
                "question_id": qid,
                "prompt": q["prompt"],
                "chosen_option": chosen or None,
                "correct_option": correct,
                "is_correct": is_correct,
                "explanation": explanation,
                "correct_explanation": q["explanations"][correct],
            }
        )

    passed = score * 3 >= max_score * 2  # >= 67% (tối thiểu 2/3 câu)
    xp_earned = module["xp_reward"] if passed else 0
    return {
        "module_key": module["module_key"],
        "difficulty_level": module["difficulty_level"],
        "topic_slug": module["topic_slug"],
        "title": module["title"],
        "score": score,
        "max_score": max_score,
        "passed": passed,
        "xp_earned": xp_earned,
        "review": review_items,
    }


def _classify_problem_status(
    problem: ProblemMetaRecord, activity: ProblemActivityRecord | None
) -> dict[str, Any]:
    if activity is None or activity.submission_count == 0:
        return {
            "status": "not_started",
            "status_label": "Chưa làm",
            "mastery_weight": 0.0,
            "xp_earned": 0,
            "attempts": 0,
            "hints_used": 0,
            "best_passed_count": 0,
            "expected_test_count": 8,
        }
    if activity.solved:
        # Không phạt XP hay điểm thành thạo khi sinh viên chủ động xin gợi ý AI (chống help avoidance).
        if activity.hints_used == 0:
            return {
                "status": "mastered_independent",
                "status_label": "Hoàn thành (tự giải)",
                "mastery_weight": 1.0,
                "xp_earned": problem.xp_reward,
                "attempts": activity.submission_count,
                "hints_used": 0,
                "best_passed_count": activity.expected_test_count,
                "expected_test_count": activity.expected_test_count,
            }
        return {
            "status": "completed_assisted",
            "status_label": f"Hoàn thành ({activity.hints_used} gợi ý)",
            "mastery_weight": 1.0,
            "xp_earned": problem.xp_reward,
            "attempts": activity.submission_count,
            "hints_used": activity.hints_used,
            "best_passed_count": activity.expected_test_count,
            "expected_test_count": activity.expected_test_count,
        }

    if activity.hints_used >= 3 or activity.submission_count >= 4:
        return {
            "status": "needs_attention",
            "status_label": "Cần ôn lại",
            "mastery_weight": 0.2,
            "xp_earned": 0,
            "attempts": activity.submission_count,
            "hints_used": activity.hints_used,
            "best_passed_count": activity.best_passed_count,
            "expected_test_count": activity.expected_test_count,
        }
    return {
        "status": "in_progress",
        "status_label": f"Đang làm ({activity.best_passed_count}/{activity.expected_test_count})",
        "mastery_weight": 0.25,
        "xp_earned": 0,
        "attempts": activity.submission_count,
        "hints_used": activity.hints_used,
        "best_passed_count": activity.best_passed_count,
        "expected_test_count": activity.expected_test_count,
    }


def compute_student_learning_profile(
    *,
    problems: list[ProblemMetaRecord],
    activities: dict[int, ProblemActivityRecord],
    latest_placement: PlacementSummaryRecord | None,
    concept_statuses: dict[str, ConceptModuleStatusRecord],
) -> dict[str, Any]:
    """Hàm thuần tính toàn bộ hồ sơ trình độ (L1-L4), mastery 6 chủ đề và lộ trình đề xuất."""
    ordered_problems = sorted(
        problems, key=lambda p: (LEVEL_ORDER.index(p.difficulty_level), p.curriculum_order, p.source_key)
    )

    problem_progress: dict[int, dict[str, Any]] = {}
    total_xp = 0
    solved_count = 0
    independent_count = 0
    needs_attention_count = 0

    format_totals: dict[str, dict[str, int]] = {
        code: {"total": 0, "solved": 0, "independent": 0}
        for code in ("coding", "debugging", "parsons", "concept_check")
    }

    for p in ordered_problems:
        state = _classify_problem_status(p, activities.get(p.id))
        problem_progress[p.id] = state
        total_xp += state["xp_earned"]
        fmt = format_totals.setdefault(p.exercise_type, {"total": 0, "solved": 0, "independent": 0})
        fmt["total"] += 1
        if state["status"] in {"mastered_independent", "completed_assisted"}:
            solved_count += 1
            fmt["solved"] += 1
            if state["status"] == "mastered_independent":
                independent_count += 1
                fmt["independent"] += 1
        elif state["status"] == "needs_attention":
            needs_attention_count += 1

    # Tính XP & thống kê cho 4 mô-đun Concept Check
    concept_by_level: dict[str, dict[str, Any]] = {}
    for module in CONCEPT_MODULES:
        mkey = module["module_key"]
        rec = concept_statuses.get(mkey)
        format_totals["concept_check"]["total"] += 1
        passed = bool(rec and rec.passed)
        if passed:
            total_xp += module["xp_reward"]
            format_totals["concept_check"]["solved"] += 1
            format_totals["concept_check"]["independent"] += 1
        concept_by_level[module["difficulty_level"]] = {
            "module_key": mkey,
            "title": module["title"],
            "passed": passed,
            "best_score": rec.best_score if rec else 0,
            "max_score": len(module["questions"]),
            "attempts": rec.attempts if rec else 0,
        }

    # Tổng hợp theo 4 cấp độ L1..L4
    level_summaries: list[dict[str, Any]] = []
    level_pct_map: dict[str, int] = {}
    level_mastery_map: dict[str, int] = {}

    for lvl in LEVEL_ORDER:
        lvl_problems = [p for p in ordered_problems if p.difficulty_level == lvl]
        lvl_total = len(lvl_problems)
        lvl_solved = sum(
            1
            for p in lvl_problems
            if problem_progress[p.id]["status"] in {"mastered_independent", "completed_assisted"}
        )
        lvl_indep = sum(
            1 for p in lvl_problems if problem_progress[p.id]["status"] == "mastered_independent"
        )
        weight_sum = sum(problem_progress[p.id]["mastery_weight"] for p in lvl_problems)
        concept_info = concept_by_level.get(lvl, {"passed": False})

        # Tính % hoàn thành kết hợp bài tập (85%) + concept check của cấp đó (15%)
        practice_ratio = (lvl_solved / lvl_total) if lvl_total else 0.0
        concept_bonus = 1.0 if concept_info.get("passed") else 0.0
        completion_pct = round((practice_ratio * 0.85 + concept_bonus * 0.15) * 100) if lvl_total else 0
        mastery_pct = (
            round(((weight_sum / lvl_total) * 0.85 + concept_bonus * 0.15) * 100)
            if lvl_total
            else 0
        )
        level_pct_map[lvl] = completion_pct
        level_mastery_map[lvl] = mastery_pct

        info = LEVEL_DEFINITIONS[lvl]
        level_summaries.append(
            {
                "code": lvl,
                "rank": info["rank"],
                "name": info["name"],
                "english_name": info["english_name"],
                "tagline": info["tagline"],
                "target_skills": info["target_skills"],
                "promotion_rule": info["promotion_rule"],
                "total_problems": lvl_total,
                "solved_problems": lvl_solved,
                "independent_problems": lvl_indep,
                "concept_check": concept_info,
                "completion_pct": completion_pct,
                "mastery_pct": mastery_pct,
                "accent": info["accent"],
            }
        )

    # Xác định trình độ hiện tại (Dynamic Proficiency Level)
    # 1) Trình độ chứng minh qua thực hành: vượt >= 70% cấp dưới sẽ thăng cấp
    practice_rank = 1
    if level_pct_map["L1"] >= 70:
        practice_rank = 2
        if level_pct_map["L2"] >= 70:
            practice_rank = 3
            if level_pct_map["L3"] >= 70:
                practice_rank = 4

    # Chỉ dựa trên tiến độ thực hành — kết quả khảo sát đầu kỳ KHÔNG được quyền "nhảy cấp" hay gắn nhãn năng lực.
    effective_rank = practice_rank
    current_level = LEVEL_ORDER[effective_rank - 1]
    current_level_info = LEVEL_DEFINITIONS[current_level]

    # Xác định trạng thái từng cấp trên lộ trình
    for summary in level_summaries:
        rank = summary["rank"]
        if summary["completion_pct"] >= 85 and summary["mastery_pct"] >= 80:
            summary["tier_status"] = "mastered"
            summary["tier_status_label"] = "Thành thạo"
        elif summary["completion_pct"] >= 70:
            summary["tier_status"] = "completed"
            summary["tier_status_label"] = "Đạt chuẩn"
        elif rank == effective_rank:
            summary["tier_status"] = "current"
            summary["tier_status_label"] = "Nhóm đang luyện"
        elif rank < effective_rank:
            summary["tier_status"] = "review"
            summary["tier_status_label"] = "Nên củng cố"
        else:
            summary["tier_status"] = "upcoming"
            summary["tier_status_label"] = "Mục tiêu kế tiếp"

    # Điều kiện lên cấp tiếp theo
    if effective_rank < 4:
        next_level = LEVEL_ORDER[effective_rank]
        next_level_info = LEVEL_DEFINITIONS[next_level]
        cur_summary = level_summaries[effective_rank - 1]
        needed_total = max(1, round(cur_summary["total_problems"] * 0.7))
        remaining_to_promote = max(0, needed_total - cur_summary["solved_problems"])
        next_level_progress_pct = min(100, round((cur_summary["completion_pct"] / 70) * 100))
        if remaining_to_promote > 0:
            next_level_gap = (
                f"Hoàn thành thêm {remaining_to_promote} bài ở cấp {current_level} "
                f"(và vượt qua kiểm tra khái niệm {current_level}) để thăng hạng lên {next_level} · {next_level_info['name']}."
            )
        elif not cur_summary["concept_check"]["passed"]:
            next_level_gap = (
                f"Bạn đã đủ số bài thực hành {current_level}! Hãy vượt qua bài Kiểm tra Khái niệm {current_level} "
                f"để chốt thăng hạng lên {next_level}."
            )
        else:
            next_level_gap = f"Bạn đã sẵn sàng chinh phục cấp {next_level} · {next_level_info['name']}!"
    else:
        next_level = None
        next_level_info = None
        cur_summary = level_summaries[3]
        next_level_progress_pct = cur_summary["mastery_pct"]
        next_level_gap = (
            "Bạn đang ở cấp cao nhất (L4). Hãy hoàn thiện các bài tối ưu và nâng cao chỉ số Tự lực lên trên 85%!"
        )

    # Tổng hợp bản đồ 6 chủ đề kiến thức
    topic_masteries: list[dict[str, Any]] = []
    placement_topics = latest_placement.topic_scores if latest_placement else {}
    for slug, tinfo in TOPIC_DEFINITIONS.items():
        t_problems = [p for p in ordered_problems if p.topic_slug == slug]
        t_total = len(t_problems)
        t_solved = sum(
            1
            for p in t_problems
            if problem_progress[p.id]["status"] in {"mastered_independent", "completed_assisted"}
        )
        t_attempted = sum(1 for p in t_problems if problem_progress[p.id]["attempts"] > 0)
        t_weight = sum(problem_progress[p.id]["mastery_weight"] for p in t_problems)
        practice_mastery = round((t_weight / t_total) * 100) if t_total else 0

        # Nếu chưa làm bài code nào ở chủ đề này nhưng đã có điểm Placement thì dùng 50% tín hiệu ban đầu
        diagnostic_signal = placement_topics.get(slug)
        if t_attempted == 0 and diagnostic_signal is not None:
            mastery_score = round(diagnostic_signal * 0.5)
            source_note = "Ước lượng từ bài định vị đầu vào"
        elif diagnostic_signal is not None and t_solved < t_total:
            mastery_score = round(practice_mastery * 0.8 + diagnostic_signal * 0.2)
            source_note = "Kết hợp thực hành + định vị"
        else:
            mastery_score = practice_mastery
            source_note = "Dựa trên kết quả thực hành"

        if mastery_score >= 80:
            band = "strong"
            band_label = "Vững vàng"
        elif mastery_score >= 45:
            band = "developing"
            band_label = "Đang tiến bộ"
        elif t_attempted > 0 or diagnostic_signal is not None:
            band = "weak"
            band_label = "Cần luyện thêm"
        else:
            band = "unassessed"
            band_label = "Chưa đánh giá"

        topic_masteries.append(
            {
                "slug": slug,
                "name": tinfo["name"],
                "short_name": tinfo["short_name"],
                "description": tinfo["description"],
                "total_problems": t_total,
                "solved_problems": t_solved,
                "mastery_score": mastery_score,
                "band": band,
                "band_label": band_label,
                "source_note": source_note,
            }
        )

    weak_topic_order = {
        item["slug"]: idx
        for idx, item in enumerate(sorted(topic_masteries, key=lambda x: x["mastery_score"]))
    }

    # Bộ đề xuất 3 bài học tiếp theo thông minh (Next Best Actions)
    recommendations: list[dict[str, Any]] = []
    seen_slugs: set[str] = set()

    def _add_rec(p: ProblemMetaRecord, reason: str, tag: str) -> None:
        if p.slug in seen_slugs or len(recommendations) >= 3:
            return
        seen_slugs.add(p.slug)
        recommendations.append(
            {
                "problem_id": p.id,
                "slug": p.slug,
                "source_key": p.source_key,
                "title": p.title,
                "difficulty_level": p.difficulty_level,
                "exercise_type": p.exercise_type,
                "exercise_type_label": EXERCISE_TYPE_DEFINITIONS[p.exercise_type]["short_label"],
                "topic_slug": p.topic_slug,
                "topic_name": TOPIC_DEFINITIONS[p.topic_slug]["short_name"],
                "xp_reward": p.xp_reward,
                "estimated_minutes": p.estimated_minutes,
                "reason": reason,
                "tag": tag,
            }
        )

    # Ưu tiên 1: bài đang làm dở hoặc cần ôn lại
    for p in ordered_problems:
        st = problem_progress[p.id]["status"]
        if st in {"needs_attention", "in_progress"}:
            reason = (
                "Bạn đã thử nhiều lần chưa đạt — hãy xem lại phần Kiến thức cốt lõi rồi gỡ lỗi từng bước."
                if st == "needs_attention"
                else "Bạn đang làm dở bài này — hoàn thiện nốt để tích lũy XP!"
            )
            _add_rec(p, reason, "Tiếp tục" if st == "in_progress" else "Cần gỡ nút")

    # Ưu tiên 2: bài ở trình độ hiện tại, ưu tiên chủ đề yếu nhất và trình tự Parsons -> Debug -> Coding
    type_priority = {"parsons": 0, "debugging": 1, "coding": 2}
    unsolved_current = [
        p
        for p in ordered_problems
        if p.difficulty_level == current_level
        and problem_progress[p.id]["status"] == "not_started"
    ]
    unsolved_current.sort(
        key=lambda p: (
            weak_topic_order.get(p.topic_slug, 99),
            type_priority.get(p.exercise_type, 9),
            p.curriculum_order,
        )
    )
    for p in unsolved_current:
        topic_name = TOPIC_DEFINITIONS[p.topic_slug]["short_name"]
        if p.exercise_type == "parsons":
            reason = f"Khởi động tư duy {current_level} dạng sắp xếp khối cho chủ đề {topic_name}."
            tag = "Khởi động Parsons"
        elif p.exercise_type == "debugging":
            reason = f"Rèn kỹ năng đọc mã & săn lỗi điển hình cấp {current_level} ({topic_name})."
            tag = "Săn lỗi thực chiến"
        else:
            reason = f"Củng cố chủ đề {topic_name} ở đúng trình độ {current_level} của bạn."
            tag = f"Phù hợp {current_level}"
        _add_rec(p, reason, tag)

    # Ưu tiên 3: nếu đã hết bài chưa làm ở cấp hiện tại, đề xuất cấp kế tiếp hoặc củng cố cấp dưới
    for p in ordered_problems:
        if problem_progress[p.id]["status"] == "not_started":
            _add_rec(
                p,
                f"Mở rộng sang cấp {p.difficulty_level} để nâng cao độ thành thạo tổng thể.",
                f"Thử thách {p.difficulty_level}",
            )

    independence_rate = round((independent_count / solved_count) * 100) if solved_count else 0
    total_problems = len(ordered_problems)
    overall_completion_pct = round((solved_count / total_problems) * 100) if total_problems else 0

    level_source_label = "Tiến độ luyện tập theo độ khó bài tập (mọi bài đều mở tự do)"

    return {
        "current_level": current_level,
        "current_level_info": current_level_info,
        "level_source_label": level_source_label,
        "next_level": next_level,
        "next_level_info": next_level_info,
        "next_level_progress_pct": next_level_progress_pct,
        "next_level_gap": next_level_gap,
        "xp_total": total_xp,
        "total_problems": total_problems,
        "solved_count": solved_count,
        "independent_count": independent_count,
        "needs_attention_count": needs_attention_count,
        "independence_rate": independence_rate,
        "overall_completion_pct": overall_completion_pct,
        "has_completed_placement": latest_placement is not None,
        "latest_placement": (
            {
                "id": latest_placement.id,
                "total_score": latest_placement.total_score,
                "max_score": latest_placement.max_score,
                "assessed_level": latest_placement.assessed_level,
                "assessed_level_name": LEVEL_DEFINITIONS[latest_placement.assessed_level]["name"],
                "topic_scores": latest_placement.topic_scores,
                "created_at": latest_placement.created_at,
            }
            if latest_placement
            else None
        ),
        "levels": level_summaries,
        "topics": topic_masteries,
        "formats": [
            {
                "code": code,
                "label": EXERCISE_TYPE_DEFINITIONS[code]["label"],
                "short_label": EXERCISE_TYPE_DEFINITIONS[code]["short_label"],
                "pedagogical_role": EXERCISE_TYPE_DEFINITIONS[code]["pedagogical_role"],
                **format_totals[code],
            }
            for code in ("concept_check", "parsons", "debugging", "coding")
        ],
        "recommended_next": recommendations,
        "problem_progress": problem_progress,
    }


def build_student_learning_profile(db: Session, student_id: int) -> dict[str, Any]:
    """Truy vấn dữ liệu học tập thực tế từ PostgreSQL và tính hồ sơ trình độ cho sinh viên."""
    problem_rows = list(
        db.scalars(
            select(Problem)
            .where(Problem.is_published.is_(True))
            .order_by(Problem.curriculum_order, Problem.source_key)
        )
    )
    problems = [
        ProblemMetaRecord(
            id=p.id,
            slug=p.slug,
            source_key=p.source_key,
            title=p.title,
            function_signature=p.function_signature,
            difficulty_level=p.difficulty_level,
            exercise_type=p.exercise_type,
            topic_slug=p.topic_slug,
            bloom_level=p.bloom_level,
            xp_reward=p.xp_reward,
            estimated_minutes=p.estimated_minutes,
            curriculum_order=p.curriculum_order,
        )
        for p in problem_rows
    ]

    # Đếm số submission theo bài
    sub_counts = dict(
        db.execute(
            select(Submission.problem_id, func.count(Submission.id))
            .where(Submission.student_id == student_id)
            .group_by(Submission.problem_id)
        ).all()
    )

    # Lấy thông tin lượt chấm hoàn tất của sinh viên
    run_rows = db.execute(
        select(
            GradingRun.id,
            GradingRun.problem_id,
            GradingRun.all_passed,
            GradingRun.expected_test_count,
        )
        .join(Submission, Submission.id == GradingRun.submission_id)
        .where(
            Submission.student_id == student_id,
            GradingRun.status == "completed",
        )
    ).all()

    run_ids = [row.id for row in run_rows]
    passed_per_run: dict[int, int] = {}
    if run_ids:
        passed_per_run = dict(
            db.execute(
                select(TestResult.grading_run_id, func.count(TestResult.id))
                .where(
                    TestResult.grading_run_id.in_(run_ids),
                    TestResult.status == "passed",
                )
                .group_by(TestResult.grading_run_id)
            ).all()
        )

    quota_rows = dict(
        db.execute(
            select(HelpQuota.problem_id, HelpQuota.used_count).where(
                HelpQuota.student_id == student_id
            )
        ).all()
    )

    runs_by_problem: dict[int, list[tuple[int, bool, int]]] = {}
    for row in run_rows:
        runs_by_problem.setdefault(row.problem_id, []).append(
            (passed_per_run.get(row.id, 0), bool(row.all_passed), row.expected_test_count)
        )

    activities: dict[int, ProblemActivityRecord] = {}
    for p in problems:
        p_runs = runs_by_problem.get(p.id, [])
        sub_cnt = int(sub_counts.get(p.id, 0))
        hints_used = int(quota_rows.get(p.id, 0))
        if sub_cnt == 0 and not p_runs and hints_used == 0:
            continue
        solved = any(all_passed for _, all_passed, _ in p_runs)
        best_passed = max((passed for passed, _, _ in p_runs), default=0)
        expected_tests = max((exp for _, _, exp in p_runs), default=8)
        activities[p.id] = ProblemActivityRecord(
            problem_id=p.id,
            submission_count=sub_cnt,
            completed_run_count=len(p_runs),
            solved=solved,
            best_passed_count=best_passed,
            expected_test_count=expected_tests,
            hints_used=hints_used,
        )

    placement_row = db.scalar(
        select(PlacementAttempt)
        .where(PlacementAttempt.student_id == student_id)
        .order_by(PlacementAttempt.created_at.desc(), PlacementAttempt.id.desc())
        .limit(1)
    )
    latest_placement = (
        PlacementSummaryRecord(
            id=placement_row.id,
            total_score=placement_row.total_score,
            max_score=placement_row.max_score,
            assessed_level=placement_row.assessed_level,
            topic_scores=dict(placement_row.topic_scores_json or {}),
            created_at=placement_row.created_at,
        )
        if placement_row is not None
        else None
    )

    concept_rows = list(
        db.scalars(
            select(ConceptAttempt).where(ConceptAttempt.student_id == student_id)
        )
    )
    concept_statuses: dict[str, ConceptModuleStatusRecord] = {}
    grouped_concepts: dict[str, list[ConceptAttempt]] = {}
    for row in concept_rows:
        grouped_concepts.setdefault(row.module_key, []).append(row)

    for mkey, attempts in grouped_concepts.items():
        best_score = max(a.score for a in attempts)
        max_score = attempts[0].max_score
        passed = any(a.passed for a in attempts)
        concept_statuses[mkey] = ConceptModuleStatusRecord(
            module_key=mkey,
            difficulty_level=attempts[0].difficulty_level,
            topic_slug=attempts[0].topic_slug,
            best_score=best_score,
            max_score=max_score,
            passed=passed,
            attempts=len(attempts),
        )

    return compute_student_learning_profile(
        problems=problems,
        activities=activities,
        latest_placement=latest_placement,
        concept_statuses=concept_statuses,
    )
