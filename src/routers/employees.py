from fastapi import APIRouter, HTTPException, status
from typing import List
from src.schemas.employee import EmployeeCreate, EmployeeReponse, EmployeeUpdate

router = APIRouter(
    prefix="/employees",
    tags=["Employees"]
)

# Temporary in-memory storage
employees_db: List[dict]=[]
current_id = 1

@router.post("/", response_model=EmployeeReponse, status_code=status.HTTP_201_CREATED)
def create_employee(employee: EmployeeCreate):
    global current_id
    new_employee = employee.model_dump()
    new_employee["id"] = current_id
    employees_db.append(new_employee)
    current_id += 1
    return new_employee

@router.get("/", response_model=List[EmployeeReponse])
def get_all_employees():
    return employees_db

@router.get("/{employee_id}",response_model=EmployeeReponse)
def get_employee(employee_id:int):
    for emp in employees_db:
        if emp["id"] == employee_id:
            return emp
    raise HTTPException(status_code=404, detail="Employee not found")

@router.put("/{employee_id}", response_model=EmployeeReponse)
def update_employee(employee_id: int, updated_data: EmployeeUpdate):
    for emp in employees_db:
        if emp["id"] == employee_id:
            update_dict = updated_data.model_dump(exclude_unset=True)
            emp.update(update_dict)
            return emp
    raise HTTPException(status_code=404, detail="Employee not found")

@router.delete("/{employee_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_employee(employee_id: int):
    for index,emp in enumerate(employees_db):
        if emp["id"] == employee_id:
            employees_db.pop(index)
            return
    raise HTTPException(status_code=404, detail="Employee not found")