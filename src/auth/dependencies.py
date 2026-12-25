from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from pymongo.collection import Collection
from src.auth.security import decode_access_token
from src.database import get_employees_collection

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/auth/login")

# 1. Current Authenticated User Dependency
def get_current_user(
    token: str = Depends(oauth2_scheme),
    employees: Collection = Depends(get_employees_collection),
) -> dict:
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate credentials",
        headers={"WWW-Authenticate": "Bearer"},
    )

    payload = decode_access_token(token)
    if payload is None:
        raise credentials_exception

    email: str | None = payload.get("sub")
    if email is None:
        raise credentials_exception

    user = employees.find_one({"email": email})
    if user is None:
        raise credentials_exception

    user["id"] = str(user.pop("_id"))
    return user

# 2. Active Account Verification Dependency
def get_current_active_user(
    current_user: dict = Depends(get_current_user),
) -> dict:
    if not current_user.get("is_active", True):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Inactive employee account",
        )
    return current_user

# 3. Reusable Role-Based Authorization Factory
def require_roles(*allowed_roles: str):
    def role_checker(
        current_user: dict = Depends(get_current_active_user),
    ) -> dict:
        user_role = current_user.get("role", "employee")
        if user_role not in allowed_roles:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Access denied. Required role(s): {', '.join(allowed_roles)}",
            )
        return current_user

    return role_checker
