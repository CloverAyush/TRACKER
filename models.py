from datetime import date, datetime
from zoneinfo import ZoneInfo

from sqlalchemy import Boolean, ForeignKey, String, UniqueConstraint
from sqlalchemy import Date
from sqlalchemy.orm import Mapped, mapped_column
from database import Base


APPLICATION_TIMEZONE = ZoneInfo("Asia/Kolkata")


def current_application_date() -> date:
    return datetime.now(APPLICATION_TIMEZONE).date()


class User(Base):

    __tablename__= "users"

    id: Mapped[int] = mapped_column(primary_key=True)
    username: Mapped[str]= mapped_column(String, nullable=False)
    hashed_password: Mapped[str] = mapped_column(String, nullable= False)

class Priorities(Base):

    __tablename__ = "priorities"

    p_id: Mapped[int]= mapped_column(primary_key=True)
    name: Mapped[str]= mapped_column(String, nullable=False)
    user_id: Mapped[int]= mapped_column(ForeignKey('users.id'), nullable=False)
    rank: Mapped[int]= mapped_column(nullable=False)

    __table_args__ = (
        UniqueConstraint("user_id", "name", name="uq_priorities_user_name"),
        UniqueConstraint("user_id", "rank", name="uq_priorities_user_rank"),
    )

class Tasks(Base):

    __tablename__ = "tasks"

    t_id: Mapped[int]= mapped_column(primary_key= True)
    user_id: Mapped[int]= mapped_column(ForeignKey('users.id'), nullable=False)
    p_id: Mapped[int]= mapped_column(ForeignKey('priorities.p_id'), nullable= False)
    title: Mapped[str] = mapped_column(String, nullable=False)
    is_completed: Mapped[bool]= mapped_column(Boolean, default=False, nullable=False)
    difficulty: Mapped[str] = mapped_column(
        String,
        default="medium",
        server_default="medium",
        nullable=False,
    )
    task_date: Mapped[date | None] = mapped_column(
        Date,
        default=current_application_date,
        nullable=True,
    )


class DailyPrioritySelection(Base):

    __tablename__ = "daily_priority_selections"

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), nullable=False)
    p_id: Mapped[int] = mapped_column(ForeignKey("priorities.p_id"), nullable=False)
    selection_date: Mapped[date] = mapped_column(Date, nullable=False)

    __table_args__ = (
        UniqueConstraint(
            "user_id",
            "p_id",
            "selection_date",
            name="uq_daily_priority_selection",
        ),
    )
