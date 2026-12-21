from pydantic import BaseModel, EmailStr, Field

class EmployeeRegister(BaseModel):
    name: str
    email: EmailStr
    password: str = Field(..., min_length=6)
    department: str | None = None

class EmployeeOut(BaseModel):
    id: str
    name: str
    email: EmailStr
    department: str | None = None

class Token(BaseModel):
    access_token: str
    token_type: str = "bearer"