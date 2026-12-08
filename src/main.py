from fastapi import FastAPI
from src.routers import employees, health

app = FastAPI(title="Employee Leave Management System",
              description="APIs for managing employees and, in later tasks, their leave.",
              version="0.1.0",
              )

app.include_router(health.router)
app.include_router(employees.router)