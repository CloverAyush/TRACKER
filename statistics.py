from collections.abc import Iterable
from datetime import date

from sqlalchemy.orm import Session

from models import DailyPrioritySelection, Priorities, Tasks


DIFFICULTY_WEIGHTS: dict[str, int] = {"easy": 15, "medium": 30, "hard": 50}
DIFFICULTIES = tuple(DIFFICULTY_WEIGHTS)


def _empty_difficulty_counts() -> dict[str, int]:
    return {difficulty: 0 for difficulty in DIFFICULTIES}


def _weighted_points(tasks: Iterable[Tasks]) -> int:
    return sum(DIFFICULTY_WEIGHTS.get(task.difficulty, 0) for task in tasks)


def _percentage(numerator: int, denominator: int) -> float | None:
    if denominator == 0:
        return None
    return round(numerator / denominator * 100, 2)


def calculate_statistics(tasks: Iterable[Tasks], today: date) -> dict:
    """Calculate derived statistics from a collection of actual task records."""
    task_list = list(tasks)
    completed = [task for task in task_list if task.is_completed]
    pending_today = [
        task for task in task_list
        if task.task_date == today and not task.is_completed
    ]
    today_tasks = [task for task in task_list if task.task_date == today]
    today_completed = [task for task in today_tasks if task.is_completed]
    previous_incomplete = [
        task for task in task_list
        if task.task_date is not None
        and task.task_date < today
        and not task.is_completed
    ]

    all_time_counts = _empty_difficulty_counts()
    for task in completed:
        if task.difficulty in all_time_counts:
            all_time_counts[task.difficulty] += 1

    today_completed_counts = _empty_difficulty_counts()
    today_pending_counts = _empty_difficulty_counts()
    for task in today_completed:
        if task.difficulty in today_completed_counts:
            today_completed_counts[task.difficulty] += 1
    for task in pending_today:
        if task.difficulty in today_pending_counts:
            today_pending_counts[task.difficulty] += 1

    planned_points = _weighted_points(today_tasks)
    completed_points = _weighted_points(today_completed)
    return {
        "all_time": {
            **all_time_counts,
            "total_completed": len(completed),
            "total_missed": len(previous_incomplete),
            "equivalent_points": _weighted_points(completed),
        },
        "today": {
            "total_tasks": len(today_tasks),
            "completed_tasks": len(today_completed),
            "pending_tasks": len(pending_today),
            "completion_percentage": _percentage(len(today_completed), len(today_tasks)),
            "total_to_completed_percentage": _percentage(
                len(today_completed), len(today_tasks)
            ),
            "completed_by_difficulty": today_completed_counts,
            "pending_by_difficulty": today_pending_counts,
            "weighted_planned": planned_points,
            "weighted_completed": completed_points,
            "weighted_completion_percentage": _percentage(completed_points, planned_points),
        },
    }


def get_user_tasks(session: Session, user_id: int) -> list[Tasks]:
    return session.query(Tasks).filter(Tasks.user_id == user_id).all()


def get_user_statistics(session: Session, user_id: int, today: date) -> dict:
    return calculate_statistics(get_user_tasks(session, user_id), today)


def get_priority_statistics(
    session: Session,
    user_id: int,
    priority_id: int,
    today: date,
) -> dict:
    tasks = session.query(Tasks).filter(
        Tasks.user_id == user_id,
        Tasks.p_id == priority_id,
    ).all()
    return calculate_statistics(tasks, today)


def get_priorities_with_statistics(
    session: Session,
    user_id: int,
    today: date,
) -> list[dict]:
    priorities = session.query(Priorities).filter(
        Priorities.user_id == user_id,
    ).order_by(Priorities.rank).all()
    return [
        {
            "p_id": priority.p_id,
            "name": priority.name,
            "rank": priority.rank,
            "stats": get_priority_statistics(session, user_id, priority.p_id, today),
        }
        for priority in priorities
    ]


def evaluate_daily_performance(
    session: Session,
    user_id: int,
    evaluation_date: date,
    today: date,
) -> dict:
    """Evaluate saved selections against tasks recorded for the same date."""
    selections = session.query(DailyPrioritySelection, Priorities).join(
        Priorities,
        (Priorities.p_id == DailyPrioritySelection.p_id)
        & (Priorities.user_id == user_id),
    ).filter(
        DailyPrioritySelection.user_id == user_id,
        DailyPrioritySelection.selection_date == evaluation_date,
    ).order_by(Priorities.rank).all()

    evaluations = []
    for selection, priority in selections:
        tasks = session.query(Tasks).filter(
            Tasks.user_id == user_id,
            Tasks.p_id == priority.p_id,
            Tasks.task_date == evaluation_date,
        ).all()
        completed = [task for task in tasks if task.is_completed]
        incomplete = [task for task in tasks if not task.is_completed]
        completed_by_difficulty = _empty_difficulty_counts()
        incomplete_by_difficulty = _empty_difficulty_counts()
        for task in completed:
            if task.difficulty in completed_by_difficulty:
                completed_by_difficulty[task.difficulty] += 1
        for task in incomplete:
            if task.difficulty in incomplete_by_difficulty:
                incomplete_by_difficulty[task.difficulty] += 1

        planned = _weighted_points(tasks)
        completed_points = _weighted_points(completed)
        evaluations.append({
            "p_id": priority.p_id,
            "name": priority.name,
            "rank": priority.rank,
            "tasks_assigned": len(tasks),
            "tasks_completed": len(completed),
            "tasks_incomplete": len(incomplete),
            "completed_by_difficulty": completed_by_difficulty,
            "incomplete_by_difficulty": incomplete_by_difficulty,
            "planned_equivalent": planned,
            "completed_equivalent": completed_points,
            "weighted_planned": planned,
            "weighted_completed": completed_points,
            "completion_percentage": _percentage(completed_points, planned),
            "weighted_completion_percentage": _percentage(completed_points, planned),
            "has_tasks": bool(tasks),
            "no_tasks": not bool(tasks),
            "tasks_left_incomplete": len(incomplete),
            "unfinished_status": (
                "pending" if evaluation_date == today
                else "missed" if evaluation_date < today
                else "scheduled"
            ),
        })

    planned_evaluations = [item for item in evaluations if item["has_tasks"]]
    weakest = min(
        planned_evaluations,
        key=lambda item: (item["completion_percentage"], item["rank"]),
        default=None,
    )
    return {
        "date": evaluation_date,
        "priorities": evaluations,
        "weakest_priority": weakest,
    }


def evaluate_long_term_priority_order(
    priority_statistics: Iterable[dict],
) -> dict:
    """Find rank inversions using actual all-time completed equivalents."""
    priorities = sorted(priority_statistics, key=lambda item: item["rank"])
    inversions = []
    for higher_index, higher in enumerate(priorities):
        higher_points = higher["stats"]["all_time"]["equivalent_points"]
        for lower in priorities[higher_index + 1:]:
            lower_points = lower["stats"]["all_time"]["equivalent_points"]
            if lower_points > higher_points:
                inversions.append({
                    "higher_ranked": {
                        "p_id": higher["p_id"],
                        "name": higher["name"],
                        "rank": higher["rank"],
                        "equivalent_points": higher_points,
                    },
                    "lower_ranked": {
                        "p_id": lower["p_id"],
                        "name": lower["name"],
                        "rank": lower["rank"],
                        "equivalent_points": lower_points,
                    },
                    "difference": lower_points - higher_points,
                })
    return {"inversions": inversions}
