from datetime import datetime, timezone
from bson import ObjectId
from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import OAuth2PasswordRequestForm
from pymongo.collection import Collection
from src.auth.dependencies import get_current_active_user
from src.auth.security import create_access_token, hash_password, verify_password
from src.database import get_employees_collection, get_leave_balances_collection
from src.schemas.auth import EmployeeOut, EmployeeRegister, Token

router = APIRouter(prefix="/auth", tags=["Authentication"])

DEFAULT_LEAVE_BALANCES = {
    "sick": 5.0,
    "casual": 7.0,
    "earned": 12.0,
}

@router.post("/register", response_model=EmployeeOut, status_code=status.HTTP_201_CREATED)
def register_employee(
    payload: EmployeeRegister,
    employees: Collection = Depends(get_employees_collection),
    leave_balances: Collection = Depends(get_leave_balances_collection),
):
    email = payload.email.lower()
    if employees.find_one({"email": email}):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="An employee with this email already exists",
        )
    if payload.manager_id:
        if not ObjectId.is_valid(payload.manager_id) or not employees.find_one(
            {"_id": ObjectId(payload.manager_id), "role": "manager"}
        ):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Invalid manager_id or target user is not a manager",)

    employee_doc = {
        "name": payload.name,
        "email": email,
        "hashed_password": hash_password(payload.password),
        "department": payload.department or "General",
        "designation": "Employee",
        "joining_date": datetime.now(timezone.utc).date().isoformat(),
        "role": payload.role,
        "manager_id": payload.manager_id,
        "is_active": True,
    }

    result = employees.insert_one(employee_doc)
    employee_id = str(result.inserted_id)
    
    leave_balances.insert_one({
        "employee_id": employee_id,
        "sick": DEFAULT_LEAVE_BALANCES["sick"],
        "casual": DEFAULT_LEAVE_BALANCES["casual"],
        "earned": DEFAULT_LEAVE_BALANCES["earned"],
    })
    
    return {
        "id": employee_id,
        "name": payload.name,
        "email": email,
        "department": employee_doc["department"],
        "role": payload.role,
        "manager_id": payload.manager_id,
    }

@router.post("/login", response_model=Token)
def login(
    form_data: OAuth2PasswordRequestForm = Depends(),
    employees: Collection = Depends(get_employees_collection),
):
    email = form_data.username.lower().strip()
    user = employees.find_one({"email": email})
    if not user or not verify_password(form_data.password, user.get("hashed_password", "")):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password",
            headers={"WWW-Authenticate": "Bearer"},
        )

    access_token = create_access_token(
        data={"sub": user["email"], "role": user.get("role", "employee")}
    )
    return {"access_token": access_token, "token_type": "bearer"}

@router.get("/me", response_model=EmployeeOut)
def get_me(current_user: dict = Depends(get_current_active_user)):
    return current_user
