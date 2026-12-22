from pydantic import BaseModel, EmailStr, Field
from typing import Literal

class EmployeeRegister(BaseModel):
    name: str
    email: EmailStr
    password: str = Field(..., min_length=6)
    department: str | None = None
    role: Literal["employee", "hr", "admin"] = "employee"
    
class EmployeeOut(BaseModel):
    id: str
    name: str
    email: EmailStr
    department: str | None = None
    role: str = "employee"

class Token(BaseModel):
    access_token: str
    token_type: str = "bearer"