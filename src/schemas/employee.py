from pydantic import BaseModel, EmailStr, Field
from typing import Optional

class EmployeeCreate(BaseModel):
    name: str = Field(...,min_length=1, max_length=50, examples=["Prasuk Shah"])
    email: EmailStr = Field(..., examples=["prasuk123@gmail.com"])
    department: str = Field (...,min_length=1, max_length=100, examples=["Accounts"])
    role: str = Field (...,min_length=1, max_length=100, examples=["Software Developer"])
    leave_balance: int=20
    phone: str | None = Field (default=None, max_length=20, examples=["+91-9897564258"])

class EmployeeUpdate(BaseModel):
    name: str = Field(..., min_length=1, max_length=50)
    email: EmailStr
    department: str = Field(..., min_length=1, max_length=50)
    role: str = Field(..., min_length=1, max_length=50)
    leave_balance: Optional[int] = None
    phone: str | None = Field(default=None, max_length=20)
    
class EmployeeReponse(EmployeeCreate):
    id: int
    name: str
    email: EmailStr
    department: str
    role: str
    leave_balance: int
    phone: str | None