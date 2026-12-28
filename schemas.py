from pydantic import BaseModel

class UserCreate(BaseModel):
    username: str
    password: str

class CreateTask(BaseModel):
    priority_id: int
    t_title: str

class GetPrioritites(BaseModel):
    priority_name: str
    completed_tasks: int
    available_tasks: int
    rank: int

class GetTasks(BaseModel):
    t_title: str
    priority_id: int
    priority_name: str
    is_completed: bool