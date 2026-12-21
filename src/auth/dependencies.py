from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from src.database import employees_collection
from src.auth.security import decode_access_token

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/auth/login")

def get_current_user(token: str = Depends(oauth2_scheme)) -> dict:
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
        
    user = employees_collection.find_one({"email": email})
    if user is None:
        raise credentials_exception
        
    user["id"] = str(user.pop("_id"))
    return user
