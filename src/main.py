from fastapi import FastAPI, Depends
from src.routers import employees, health,  auth    
from contextlib import asynccontextmanager
from src.database import client
from src.auth.dependencies import get_current_user
@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup
    client.admin.command("ping")
    print("MongoDB connected.")
    yield
    # Shutdown
    client.close()  
    print("MongoDB connection closed.")

app = FastAPI(
    title="Employee Leave Management System",
    description="APIs for managing employees and, in later tasks, their leave.",
    version="0.1.0",
    lifespan=lifespan,
)
app.include_router(health.router)
app.include_router(auth.router)
app.include_router(
    employees.router,
    dependencies=[Depends(get_current_user)]
)