from fastapi import FastAPI, Depends
from auth import get_current_user, router
from database import get_session
from sqlalchemy.orm import Session
from schemas import UserCreate, CreateTask, GetPrioritites, GetTasks
from secuirity import get_password_hash
from models import User, Priorities, Tasks


app= FastAPI()
app.include_router(router)

@app.get("/")
def read_root(session: Session= Depends(get_session)):
    return {"message": "hello world"}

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


@app.post("/create-task")
def create_task(task: CreateTask, user: User= Depends(get_current_user),session: Session= Depends(get_session)):

    new_task= Tasks(
        p_id= task.priority_id,
        title= task.t_title,
        user_id= user.id
    )

    session.add(new_task)
    session.commit()

    return {"Task Created" : new_task.p_id}


@app.get("/get-priorities", response_model= list[GetPrioritites])
def get_priorities(user: User=Depends(get_current_user), session: Session= Depends(get_session)):

    priorities= session.query(Priorities).filter(
        Priorities.user_id== user.id
    ).all()


    return priorities

@app.get("get-tasks-all", response_model=list[GetTasks])
def get_tasks_all(user: User= Depends(get_current_user), session: Session= Depends(get_session)):

    priority_wise_tasks= []
    tasks_all = session.query(Tasks).filter(
        Tasks.user_id== user.id
    ).all()

    



