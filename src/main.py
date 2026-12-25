from contextlib import asynccontextmanager
from fastapi import FastAPI
from src.database import client
from src.routers import auth, employees, health, leaves, managers

@asynccontextmanager
async def lifespan(app: FastAPI):
    client.admin.command("ping")
    print("MongoDB connected.")
    yield
    client.close()
    print("MongoDB connection closed.")

app = FastAPI(
    title="Employee Leave Management System",
    description="APIs for managing employees and their leave with dependency injection.",
    version="0.1.0",
    lifespan=lifespan,
)

app.include_router(health.router)
app.include_router(auth.router)
app.include_router(employees.router)
app.include_router(leaves.router)
app.include_router(managers.router)