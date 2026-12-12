from auth import get_current_user
from supabase_client import new_client
from contextlib import asynccontextmanager
from fastapi import Depends, HTTPException
from fastapi import FastAPI, Request, Response
from fastapi.responses import JSONResponse
from fastapi.exceptions import RequestValidationError
from pydantic import BaseModel
from typing import Optional
import repository


# Create and seed the PostgreSQL table when the server starts
@asynccontextmanager
async def lifespan(app: FastAPI):
    repository.init_db()
    yield


app = FastAPI(lifespan=lifespan)


class Tasks(BaseModel):
    id: Optional[int] = None  # PostgreSQL generates the ID
    title: str
    done: bool


# Return 400 instead of FastAPI's default 422 for invalid requests
@app.exception_handler(RequestValidationError)
async def validation_error(request: Request, exc: RequestValidationError):
    return JSONResponse(status_code=400, content={"error": "Invalid request"})


# Root directory
@app.get("/")
def get_task():
    return {"status": "success", "message": "welcome to the backend server"}


# Fetch all tasks
@app.get("/tasks")
def get_tasks():
    return repository.get_tasks()


# Fetch a specific task by its ID
@app.get("/tasks/{id}")
def read_task(id: int):
    task = repository.read_task(id)
    if task is None:
        return JSONResponse(status_code=404, content={"error": "Task not found"})
    return task


# Create a task
@app.post("/tasks", status_code=201)
def create_task(task: Tasks):
    if not task.title.strip():
        return JSONResponse(status_code=400, content={"error": "Missing title"})
    return repository.create_task(task.title, task.done)


# Update a task
@app.put("/tasks/{id}")
def update_task(id: int, updated_data: Tasks):
    if not updated_data.title.strip():
        return JSONResponse(status_code=400, content={"error": "Missing title"})
    task = repository.update_task(id, updated_data.title, updated_data.done)
    if task is None:
        return JSONResponse(status_code=404, content={"error": "Task not found"})
    return task


# Delete a task
@app.delete("/tasks/{id}", status_code=204, response_class=Response)
def delete_task(id: int):
    if not repository.delete_task(id):
        return JSONResponse(status_code=404, content={"error": "Task not found"})
    return Response(status_code=204)


# HTTP exception handler
@app.exception_handler(HTTPException)
async def http_error(request: Request, exc: HTTPException):
    return JSONResponse(
        status_code=exc.status_code,
        content={"error": exc.detail},
        headers=exc.headers
    )
    
# public endpoint
@app.get("/public/info")
def public_info():
    return {
        "message": "Welcome stranger! This info is public."
    }
    
    
    
# protected profile endpoint
@app.get("/protected/profile")
def profile(user=Depends(get_current_user)):
    return {
        "id": user.id,
        "email": user.email,
        "created_at": user.created_at
    }
    
    
# second protected endpoint
@app.get("/protected/dashboard")
def dashboard(user=Depends(get_current_user)):
    return {
        "message": "Welcome to your dashboard",
        "email": user.email
    }