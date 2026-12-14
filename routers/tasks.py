from datetime import datetime
from typing import Optional

from fastapi import APIRouter, HTTPException, Query, Response, status

from database import tasks_db
from schemas import TaskCreate, TaskResponse, TaskUpdate

router = APIRouter(
    prefix="/tasks",
    tags=["tasks"],
    responses={404: {"description": "Task not found"}},
)


def _calc_quadrant(is_important: bool, is_urgent: bool) -> str:
    if is_important and is_urgent:
        return "Q1"
    if is_important and not is_urgent:
        return "Q2"
    if not is_important and is_urgent:
        return "Q3"
    return "Q4"


def _find_task(task_id: int) -> Optional[dict]:
    return next((task for task in tasks_db if task.get("id") == task_id), None)


@router.get("")
async def get_all_tasks() -> dict:
    return {
        "count": len(tasks_db),
        "tasks": tasks_db,
    }


@router.get("/status/{task_status}")
async def get_tasks_by_status(task_status: str) -> dict:
    if task_status not in ("completed", "pending"):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Статус не найден. Используйте 'completed' или 'pending'",
        )

    is_completed = task_status == "completed"
    filtered_tasks = [
        task for task in tasks_db if bool(task.get("completed")) is is_completed
    ]

    return {
        "status": task_status,
        "count": len(filtered_tasks),
        "tasks": filtered_tasks,
    }


@router.get("/search")
async def search_tasks(
    q: str = Query(
        ...,
        min_length=2,
        description="Ключевое слово для поиска (минимум 2 символа)",
    )
) -> dict:
    query_clean = q.strip()
    if len(query_clean) < 2:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Ключевое слово должно содержать минимум 2 символа",
        )

    query_lower = query_clean.casefold()
    matched_tasks = [
        task
        for task in tasks_db
        if query_lower in str(task.get("title", "")).casefold()
        or query_lower in str(task.get("description") or "").casefold()
    ]

    if not matched_tasks:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Задачи по запросу '{query_clean}' не найдены",
        )

    return {
        "query": query_clean,
        "count": len(matched_tasks),
        "tasks": matched_tasks,
    }


@router.get("/quadrant/{quadrant}")
async def get_tasks_by_quadrant(quadrant: str) -> dict:
    if quadrant not in ["Q1", "Q2", "Q3", "Q4"]:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Неверный квадрант. Используйте: Q1, Q2, Q3, Q4",
        )

    filtered_tasks = [task for task in tasks_db if task.get("quadrant") == quadrant]
    return {
        "quadrant": quadrant,
        "count": len(filtered_tasks),
        "tasks": filtered_tasks,
    }


@router.get("/{task_id}", response_model=TaskResponse)
async def get_task_by_id(task_id: int) -> TaskResponse:
    task = _find_task(task_id)
    if not task:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Задача с ID {task_id} не найдена",
        )
    return task


@router.post("/", response_model=TaskResponse, status_code=status.HTTP_201_CREATED)
async def create_task(task: TaskCreate) -> TaskResponse:
    new_id = max([t.get("id", 0) for t in tasks_db], default=0) + 1
    new_task = {
        "id": new_id,
        "title": task.title,
        "description": task.description,
        "is_important": task.is_important,
        "is_urgent": task.is_urgent,
        "quadrant": _calc_quadrant(task.is_important, task.is_urgent),
        "completed": False,
        "created_at": datetime.now(),
        "completed_at": None,
    }
    tasks_db.append(new_task)
    return new_task


@router.put("/{task_id}", response_model=TaskResponse)
async def update_task(task_id: int, task_update: TaskUpdate) -> TaskResponse:
    task = _find_task(task_id)
    if not task:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Задача с ID {task_id} не найдена",
        )

    update_data = task_update.model_dump(exclude_unset=True)
    for field, value in update_data.items():
        task[field] = value

    if "is_important" in update_data or "is_urgent" in update_data:
        task["quadrant"] = _calc_quadrant(
            bool(task.get("is_important")),
            bool(task.get("is_urgent")),
        )

    return task


@router.patch("/{task_id}/complete", response_model=TaskResponse)
async def complete_task(task_id: int) -> TaskResponse:
    task = _find_task(task_id)
    if not task:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Задача с ID {task_id} не найдена",
        )

    task["completed"] = True
    task["completed_at"] = datetime.now()
    return task


@router.delete("/{task_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_task(task_id: int):
    task = _find_task(task_id)
    if not task:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Задача с ID {task_id} не найдена",
        )

    tasks_db.remove(task)
    return Response(status_code=status.HTTP_204_NO_CONTENT)