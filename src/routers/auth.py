from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import OAuth2PasswordRequestForm
from src.database import employees_collection
from src.schemas.auth import EmployeeRegister, EmployeeOut, Token
from src.auth.security import hash_password, verify_password, create_access_token
from src.auth.dependencies import get_current_user
from datetime import datetime, timezone

router = APIRouter(prefix="/auth", tags=["Authentication"])

@router.post("/register", response_model=EmployeeOut, status_code=status.HTTP_201_CREATED)
def register_employee(payload: EmployeeRegister):  # Removed 'async'
    existing = employees_collection.find_one({"email": payload.email})  # Removed 'await'
    if existing:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="An employee with this email already exists"
        )
    
    employee_doc = {
    "name": payload.name,
    "email": payload.email,
    "hashed_password": hash_password(payload.password),
    "department": payload.department or "General",
    "designation": "Employee",
    "joining_date": datetime.now(timezone.utc).date().isoformat(),
    "role": "employee",
    "is_active": True,
}
    
    result = employees_collection.insert_one(employee_doc)  # Removed 'await'
    return {
        "id": str(result.inserted_id),
        "name": payload.name,
        "email": payload.email,
        "department": payload.department,
    }

@router.post("/login", response_model=Token)
def login(form_data: OAuth2PasswordRequestForm = Depends()):  # Removed 'async'
    user = employees_collection.find_one({"email": form_data.username})  # Removed 'await'
    if not user or not verify_password(form_data.password, user.get("hashed_password", "")):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password",
            headers={"WWW-Authenticate": "Bearer"},
        )
    
    access_token = create_access_token(data={"sub": user["email"]})
    return {"access_token": access_token, "token_type": "bearer"}

@router.get("/me", response_model=EmployeeOut)
def get_me(current_user: dict = Depends(get_current_user)):  # Removed 'async'
    return current_user

