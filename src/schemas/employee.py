from datetime import date
from typing import Optional
from pydantic import BaseModel, EmailStr, Field
from src.schemas.auth import RoleType

class EmployeeCreate(BaseModel):
    name: str = Field(..., min_length=1, max_length=50, examples=["Prasuk Shah"])
    email: EmailStr = Field(..., examples=["prasuk123@gmail.com"])
    department: str = Field(..., min_length=1, max_length=100, examples=["Accounts"])
    designation: str = Field(..., min_length=1, max_length=100, examples=["Senior Analyst"])
    joining_date: date = Field(..., examples=["2026-01-15"])
    manager_id: Optional[str] = None
    role: str = Field(default="employee", min_length=1, max_length=100, examples=["employee"])
    is_active: bool = True
    leave_balance: Optional[int] = None
    phone: str | None = Field(default=None, max_length=20, examples=["+91-9897564258"])

class EmployeeUpdate(BaseModel):
    name: Optional[str] = Field(default=None, min_length=1, max_length=50)
    email: Optional[EmailStr] = None
    department: Optional[str] = Field(default=None, min_length=1, max_length=50)
    designation: Optional[str] = Field(default=None, min_length=1, max_length=100)
    joining_date: Optional[date] = None
    manager_id: Optional[str] = None
    role: Optional[str] = Field(default=None, min_length=1, max_length=50)
    is_active: Optional[bool] = None
    leave_balance: Optional[int] = None
    phone: str | None = Field(default=None, max_length=20)

class EmployeeResponse(BaseModel):
    id: str
    name: str
    email: EmailStr
    department: Optional[str] = None
    designation: Optional[str] = None
    joining_date: Optional[date] = None
    manager_id: Optional[str] = None
    role: Optional[str] = "employee"
    is_active: bool = True
    leave_balance: Optional[int] = None
    phone: str | None = None
