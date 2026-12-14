from fastapi import FastAPI

from routers import tasks

app = FastAPI(
    title="ToDo лист API",
    description="API для управления задачами с использованием матрицы Эйзенхауэра",
    version="1.0.0",
    contact={
        "name": "Ayk",
    },
)

app.include_router(tasks.router)


@app.get("/")
async def welcome() -> dict:
    return {
        "message": "Привет, студент!",
        "api_title": app.title,
        "api_description": app.description,
        "api_version": app.version,
        "api_author": app.contact["name"] if app.contact else None,
    }

@app.post("/tasks")
async def create_task(task: dict):
    return {"message": "Задача успешно создана", "task": task}

