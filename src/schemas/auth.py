from pydantic import BaseModel, EmailStr, Field
from typing import Literal, Optional

RoleType = Literal["employee", "manager", "admin"]

class EmployeeRegister(BaseModel):
    name: str
    email: EmailStr
    password: str = Field(..., min_length=6)
    department: str | None = None
    role: RoleType = "employee"
    manager_id: Optional[str] = None
    
class EmployeeOut(BaseModel):
    id: str
    name: str
    email: EmailStr
    department: str | None = None
    role: RoleType = "employee"
    manager_id: Optional[str] = None

class Token(BaseModel):
    access_token: str
    token_type: str = "bearer"