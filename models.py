from sqlalchemy import Integer, String, Boolean, ForeignKey
from sqlalchemy.orm import Mapped, mapped_column
from database import Base


class User(Base):

    __tablename__= "users"

    id: Mapped[int] = mapped_column(primary_key=True)
    username: Mapped[str]= mapped_column(String, nullable=False)
    hashed_password: Mapped[str] = mapped_column(String, nullable= False)

class Priorities(Base):

    __tablename__ = "priorities"

    p_id: Mapped[int]= mapped_column(primary_key=True)
    name: Mapped[str]= mapped_column(String, nullable=False, unique= True)
    user_id: Mapped[int]= mapped_column(ForeignKey('users.id'), nullable=False)
    rank: Mapped[int]= mapped_column(nullable=False, unique=True)
    available_tasks: Mapped[int]= mapped_column(nullable=False, default= 0)
    completed_tasks: Mapped[int]= mapped_column(nullable= False, default= 0)

class Tasks(Base):

    __tablename__ = "tasks"

    t_id: Mapped[int]= mapped_column(primary_key= True)
    user_id: Mapped[int]= mapped_column(ForeignKey('users.id'), nullable=False)
    p_id: Mapped[int]= mapped_column(ForeignKey('priorities.p_id'), nullable= False)
    title: Mapped[str] = mapped_column(String, nullable=False)
    is_completed: Mapped[bool]= mapped_column(Boolean, default= False, nullable= False)

    

