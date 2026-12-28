from datetime import date

import os

from fastapi import Body, Depends, FastAPI, HTTPException, Query, status
from fastapi.middleware.cors import CORSMiddleware
from auth import get_current_user, router
from database import engine, get_session, initialize_database
from sqlalchemy import text
from sqlalchemy.exc import IntegrityError, SQLAlchemyError
from sqlalchemy.orm import Session
from schemas import (
    CreateTask,
    CompletedTaskStats,
    DailyPrioritySelectionRequest,
    GetPrioritites,
    GetTasks,
    PriorityCreate,
    PriorityRead,
    PriorityUpdate,
    TaskCreate,
    TaskRead,
    TaskUpdate,
    UserCreate,
)
from secuirity import get_password_hash
from models import DailyPrioritySelection, User, Priorities, Tasks
from models import current_application_date
from statistics import (
    DIFFICULTY_WEIGHTS,
    evaluate_daily_performance,
    evaluate_long_term_priority_order,
    get_priority_statistics,
    get_priorities_with_statistics,
    get_user_tasks,
    get_user_statistics,
)


app= FastAPI()
app.include_router(router)
configured_origins = [
    origin.strip()
    for origin in os.getenv("CORS_ORIGINS", "").split(",")
    if origin.strip()
]
local_origins = ["http://localhost:5173", "http://127.0.0.1:5173"]
environment = os.getenv("ENVIRONMENT", "development").strip().lower()
if environment not in {"production", "prod", "staging"}:
    allowed_origins = list(dict.fromkeys(local_origins + configured_origins))
else:
    allowed_origins = list(dict.fromkeys(configured_origins))
    if not allowed_origins:
        raise RuntimeError("CORS_ORIGINS must be set when ENVIRONMENT is production or staging")

app.add_middleware(
    CORSMiddleware,
    allow_origins=allowed_origins,
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"],
    allow_headers=["Authorization", "Content-Type"],
)


@app.on_event("startup")
def startup_database() -> None:
    initialize_database()


def _task_response(task: Tasks, priority: Priorities) -> dict:
    return {
        "t_id": task.t_id,
        "title": task.title,
        "p_id": task.p_id,
        "priority_name": priority.name,
        "difficulty": task.difficulty,
        "is_completed": task.is_completed,
        "task_date": task.task_date,
    }


def _priority_response(priority: Priorities, session: Session) -> dict:
    return {
        "p_id": priority.p_id,
        "name": priority.name,
        "rank": priority.rank,
        "stats": get_priority_statistics(
            session,
            priority.user_id,
            priority.p_id,
            current_application_date(),
        ),
    }

@app.get("/")
def read_root(session: Session= Depends(get_session)):
    return {"message": "hello world"}


@app.get("/health")
def health_check():
    try:
        with engine.connect() as connection:
            connection.execute(text("SELECT 1"))
    except SQLAlchemyError as exc:
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail="Database unavailable") from exc
    return {"status": "ok"}

@app.post("/register")
def register(user: UserCreate ,session: Session= Depends(get_session)):

    hashed_password= get_password_hash(user.password)

    new_user= User(
        username= user.username,
        hashed_password= hashed_password
    )

    session.add(new_user)
    session.commit()


    return {"Registration Successful:" :user.username, "user_id: " : new_user.id}



@app.post("/priorities", response_model=PriorityRead, status_code=status.HTTP_201_CREATED)
def create_priority(
    priority: PriorityCreate,
    user: User = Depends(get_current_user),
    session: Session = Depends(get_session),
):
    new_priority = Priorities(name=priority.name, rank=priority.rank, user_id=user.id)
    session.add(new_priority)
    try:
        session.commit()
    except IntegrityError:
        session.rollback()
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Priority name or rank already exists")
    session.refresh(new_priority)
    return _priority_response(new_priority, session)


@app.get("/priorities", response_model=list[PriorityRead])
def get_priorities(user: User = Depends(get_current_user), session: Session = Depends(get_session)):
    today = current_application_date()
    return get_priorities_with_statistics(session, user.id, today)


@app.patch("/priorities/{priority_id}", response_model=PriorityRead)
def update_priority(
    priority_id: int,
    priority: PriorityUpdate,
    user: User = Depends(get_current_user),
    session: Session = Depends(get_session),
):
    existing = session.query(Priorities).filter(
        Priorities.p_id == priority_id,
        Priorities.user_id == user.id,
    ).first()
    if existing is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Priority not found")
    if priority.name is None and priority.rank is None:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="At least one field is required")

    if priority.name is not None:
        existing.name = priority.name
    if priority.rank is not None:
        existing.rank = priority.rank
    try:
        session.commit()
    except IntegrityError:
        session.rollback()
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Priority name or rank already exists")
    session.refresh(existing)
    return _priority_response(existing, session)


@app.delete("/priorities/{priority_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_priority(
    priority_id: int,
    user: User = Depends(get_current_user),
    session: Session = Depends(get_session),
):
    existing = session.query(Priorities).filter(
        Priorities.p_id == priority_id,
        Priorities.user_id == user.id,
    ).first()
    if existing is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Priority not found")
    if session.query(Tasks).filter(Tasks.p_id == priority_id).first() is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Cannot delete a priority with associated tasks",
        )
    if session.query(DailyPrioritySelection).filter(
        DailyPrioritySelection.p_id == priority_id,
    ).first() is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Cannot delete a priority with daily selection history",
        )
    session.delete(existing)
    session.commit()
    return None


@app.post("/tasks", response_model=TaskRead, status_code=status.HTTP_201_CREATED)
def create_task(
    task: TaskCreate,
    user: User = Depends(get_current_user),
    session: Session = Depends(get_session),
):
    priority = session.query(Priorities).filter(
        Priorities.p_id == task.priority_id,
        Priorities.user_id == user.id,
    ).first()
    if priority is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Priority not found")

    new_task = Tasks(
        p_id=task.priority_id,
        title=task.title,
        difficulty=task.difficulty,
        user_id=user.id,
        is_completed=False,
        task_date=current_application_date(),
    )
    session.add(new_task)
    session.commit()
    session.refresh(new_task)
    return _task_response(new_task, priority)


@app.get("/tasks", response_model=list[TaskRead])
def get_tasks(
    priority_id: int | None = None,
    user: User = Depends(get_current_user),
    session: Session = Depends(get_session),
):
    query = session.query(Tasks, Priorities).join(
        Priorities,
        (Priorities.p_id == Tasks.p_id) & (Priorities.user_id == user.id),
    ).filter(
        Tasks.user_id == user.id,
        Tasks.task_date == current_application_date(),
    )
    if priority_id is not None:
        query = query.filter(Tasks.p_id == priority_id)
    return [_task_response(task, priority) for task, priority in query.order_by(Tasks.t_id).all()]


@app.get("/tasks/previous", response_model=list[TaskRead])
def get_previous_tasks(
    user: User = Depends(get_current_user),
    session: Session = Depends(get_session),
):
    today = current_application_date()
    query = session.query(Tasks, Priorities).join(
        Priorities,
        (Priorities.p_id == Tasks.p_id) & (Priorities.user_id == user.id),
    ).filter(
        Tasks.user_id == user.id,
        (Tasks.task_date < today) | (Tasks.task_date.is_(None)),
    )
    return [_task_response(task, priority) for task, priority in query.order_by(Tasks.task_date, Tasks.t_id).all()]


@app.patch("/tasks/{task_id}", response_model=TaskRead)
def update_task(
    task_id: int,
    task: TaskUpdate,
    user: User = Depends(get_current_user),
    session: Session = Depends(get_session),
):
    existing = session.query(Tasks).filter(
        Tasks.t_id == task_id,
        Tasks.user_id == user.id,
    ).first()
    if existing is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Task not found")
    if not task.model_fields_set:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="At least one field is required")

    if task.priority_id is not None:
        priority = session.query(Priorities).filter(
            Priorities.p_id == task.priority_id,
            Priorities.user_id == user.id,
        ).first()
        if priority is None:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Priority not found")
        existing.p_id = task.priority_id
    else:
        priority = session.query(Priorities).filter(
            Priorities.p_id == existing.p_id,
            Priorities.user_id == user.id,
        ).first()
        if priority is None:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Priority not found")

    if task.title is not None:
        existing.title = task.title
    if task.difficulty is not None:
        existing.difficulty = task.difficulty
    if task.is_completed is not None:
        existing.is_completed = task.is_completed

    session.commit()
    session.refresh(existing)
    return _task_response(existing, priority)


@app.post("/tasks/{task_id}/complete", response_model=TaskRead)
def complete_task(
    task_id: int,
    user: User = Depends(get_current_user),
    session: Session = Depends(get_session),
):
    existing = session.query(Tasks).filter(
        Tasks.t_id == task_id,
        Tasks.user_id == user.id,
    ).first()
    if existing is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Task not found")

    existing.is_completed = True
    session.commit()
    session.refresh(existing)
    priority = session.query(Priorities).filter(
        Priorities.p_id == existing.p_id,
        Priorities.user_id == user.id,
    ).first()
    if priority is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Priority not found")
    return _task_response(existing, priority)


@app.get("/stats/completed-tasks", response_model=CompletedTaskStats)
def get_completed_task_stats(
    user: User = Depends(get_current_user),
    session: Session = Depends(get_session),
):
    all_time = get_user_statistics(session, user.id, current_application_date())["all_time"]
    return {
        "counts": {
            "hard": all_time["hard"],
            "medium": all_time["medium"],
            "easy": all_time["easy"],
        },
        "total_completed": all_time["total_completed"],
        "equivalent_points": all_time["equivalent_points"],
    }


@app.get("/stats/tasks")
def get_task_statistics(
    user: User = Depends(get_current_user),
    session: Session = Depends(get_session),
):
    today = current_application_date()
    global_stats = get_user_statistics(session, user.id, today)
    priority_stats = get_priorities_with_statistics(session, user.id, today)
    return {
        "global": global_stats,
        "all_time": global_stats["all_time"],
        "today": global_stats["today"],
        "priorities": priority_stats,
        "long_term_evaluation": evaluate_long_term_priority_order(priority_stats),
    }


@app.get("/stats/overview")
def get_stats_overview(
    user: User = Depends(get_current_user),
    session: Session = Depends(get_session),
):
    """Return the complete statistics payload needed by the Stats screen."""
    today = current_application_date()
    user_tasks = get_user_tasks(session, user.id)
    user_stats = get_user_statistics(session, user.id, today)
    priority_stats = get_priorities_with_statistics(session, user.id, today)
    ordered_priorities = sorted(
        priority_stats,
        key=lambda item: (item["stats"]["all_time"]["equivalent_points"], item["rank"], item["p_id"]),
    )
    all_time = user_stats["all_time"]
    today_stats = user_stats["today"]
    total_tasks = len(user_tasks)
    previous_incomplete = sum(
        1
        for task in user_tasks
        if not task.is_completed
        and (task.task_date is None or task.task_date < today)
    )

    return {
        "date": today,
        "all_time": {
            "completed_tasks": all_time["total_completed"],
            "total_tasks": total_tasks,
            "completion_percentage": round(all_time["total_completed"] / total_tasks * 100, 2)
            if total_tasks else 0,
            "missed_tasks": previous_incomplete,
            "equivalent_points": all_time["equivalent_points"],
            "difficulty": {
                difficulty: {
                    "completed_tasks": all_time[difficulty],
                    "equivalent_points": all_time[difficulty] * DIFFICULTY_WEIGHTS[difficulty],
                }
                for difficulty in DIFFICULTY_WEIGHTS
            },
        },
        "today": {
            "completed_tasks": today_stats["completed_tasks"],
            "pending_tasks": today_stats["pending_tasks"],
            "total_tasks": today_stats["total_tasks"],
            "weighted_completed": today_stats["weighted_completed"],
            "weighted_planned": today_stats["weighted_planned"],
            "weighted_completion_percentage": today_stats["weighted_completion_percentage"] or 0,
        },
        "invested_priorities": {
            "highest": {
                "p_id": ordered_priorities[-1]["p_id"],
                "name": ordered_priorities[-1]["name"],
                "rank": ordered_priorities[-1]["rank"],
                "equivalent_points": ordered_priorities[-1]["stats"]["all_time"]["equivalent_points"],
            } if ordered_priorities else None,
            "lowest": {
                "p_id": ordered_priorities[0]["p_id"],
                "name": ordered_priorities[0]["name"],
                "rank": ordered_priorities[0]["rank"],
                "equivalent_points": ordered_priorities[0]["stats"]["all_time"]["equivalent_points"],
            } if ordered_priorities else None,
        },
        "priorities": [
            {
                "p_id": item["p_id"],
                "name": item["name"],
                "rank": item["rank"],
                "equivalent_points": item["stats"]["all_time"]["equivalent_points"],
                "completed_tasks": item["stats"]["all_time"]["total_completed"],
            }
            for item in sorted(priority_stats, key=lambda item: (item["rank"], item["p_id"]))
        ],
        "long_term_evaluation": evaluate_long_term_priority_order(priority_stats),
    }


@app.get("/daily-priorities")
def get_daily_priorities(
    selection_date: date | None = Query(default=None, alias="date"),
    user: User = Depends(get_current_user),
    session: Session = Depends(get_session),
):
    selected_date = selection_date or current_application_date()
    evaluation = evaluate_daily_performance(
        session, user.id, selected_date, current_application_date()
    )
    return evaluation


@app.put("/daily-priorities")
def replace_daily_priorities(
    payload: DailyPrioritySelectionRequest | list[int] = Body(...),
    selection_date: date | None = Query(default=None, alias="date"),
    user: User = Depends(get_current_user),
    session: Session = Depends(get_session),
):
    selected_date = selection_date or current_application_date()
    priority_ids = payload.priority_ids if isinstance(payload, DailyPrioritySelectionRequest) else payload
    if len(priority_ids) != len(set(priority_ids)):
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail="Duplicate priority IDs are not allowed")

    priorities = session.query(Priorities).filter(
        Priorities.user_id == user.id,
        Priorities.p_id.in_(priority_ids),
    ).all() if priority_ids else []
    if len(priorities) != len(priority_ids):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="One or more priorities not found")

    session.query(DailyPrioritySelection).filter(
        DailyPrioritySelection.user_id == user.id,
        DailyPrioritySelection.selection_date == selected_date,
    ).delete(synchronize_session=False)
    session.add_all([
        DailyPrioritySelection(
            user_id=user.id,
            p_id=priority_id,
            selection_date=selected_date,
        )
        for priority_id in priority_ids
    ])
    session.commit()
    return get_daily_priorities(selected_date, user, session)


@app.get("/stats/daily")
def get_daily_statistics(
    selection_date: date = Query(..., alias="date"),
    user: User = Depends(get_current_user),
    session: Session = Depends(get_session),
):
    return evaluate_daily_performance(
        session, user.id, selection_date, current_application_date()
    )


@app.get("/stats/priority-order")
def get_priority_order_evaluation(
    user: User = Depends(get_current_user),
    session: Session = Depends(get_session),
):
    priority_stats = get_priorities_with_statistics(
        session, user.id, current_application_date()
    )
    return evaluate_long_term_priority_order(priority_stats)


@app.delete("/tasks/{task_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_task(
    task_id: int,
    user: User = Depends(get_current_user),
    session: Session = Depends(get_session),
):
    existing = session.query(Tasks).filter(
        Tasks.t_id == task_id,
        Tasks.user_id == user.id,
    ).first()
    if existing is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Task not found")
    session.delete(existing)
    session.commit()
    return None
