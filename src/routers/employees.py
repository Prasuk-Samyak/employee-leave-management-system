from typing import List
from bson import ObjectId
from fastapi import APIRouter, Depends, HTTPException, status
from pymongo.collection import Collection
from src.auth.dependencies import get_current_active_user, require_roles
from src.database import get_employees_collection
from src.schemas.employee import EmployeeCreate, EmployeeResponse, EmployeeUpdate

router = APIRouter(prefix="/employees", tags=["Employees"])

def serialize_employee(emp: dict) -> dict:
    emp["id"] = str(emp.pop("_id"))
    return emp

def validate_object_id(employee_id: str) -> ObjectId:
    if not ObjectId.is_valid(employee_id):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid employee ID format",
        )
    return ObjectId(employee_id)

# Restricted to admin or hr
@router.post("/", response_model=EmployeeResponse, status_code=status.HTTP_201_CREATED)
def create_employee(
    employee: EmployeeCreate,
    employees: Collection = Depends(get_employees_collection),
    current_user: dict = Depends(require_roles("admin")),
):
    if employees.find_one({"email": employee.email.lower()}):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="An employee with this email already exists",
        )

    new_employee = employee.model_dump()
    new_employee["email"] = new_employee["email"].lower()
    new_employee["joining_date"] = new_employee["joining_date"].isoformat()

    result = employees.insert_one(new_employee)
    created_emp = employees.find_one({"_id": result.inserted_id})
    return serialize_employee(created_emp)

#  Admin & Manager: Admin views all employees; Manager views direct reports
@router.get("/", response_model=List[EmployeeResponse])
def get_all_employees(
    employees: Collection = Depends(get_employees_collection),
    current_user: dict = Depends(require_roles("admin", "manager")),
):
    if current_user.get("role") == "manager":
        cursor = employees.find({"manager_id": current_user["id"]})
    else:
        cursor = employees.find()
    return [serialize_employee(emp) for emp in cursor]

@router.get("/{employee_id}", response_model=EmployeeResponse)
def get_employee(
    employee_id: str,
    employees: Collection = Depends(get_employees_collection),
    current_user: dict = Depends(get_current_active_user),
):
    obj_id = validate_object_id(employee_id)
    emp = employees.find_one({"_id": obj_id})
    if not emp:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Employee not found")
    role = current_user.get("role", "employee")
    is_self = employee_id == current_user["id"]
    is_direct_manager = role == "manager" and emp.get("manager_id") == current_user["id"]

    if not (role == "admin" or is_self or is_direct_manager):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Not authorized to view this employee profile",
        )
    return serialize_employee(emp)

# Restricted to admin or hr
@router.put("/{employee_id}", response_model=EmployeeResponse)
def update_employee(
    employee_id: str,
    updated_data: EmployeeUpdate,
    employees: Collection = Depends(get_employees_collection),
    current_user: dict = Depends(require_roles("admin")),
):
    obj_id = validate_object_id(employee_id)
    update_dict = updated_data.model_dump(exclude_unset=True)

    if not update_dict:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="No fields provided for update",
        )

    if "joining_date" in update_dict and update_dict["joining_date"] is not None:
        update_dict["joining_date"] = update_dict["joining_date"].isoformat()

    result = employees.update_one({"_id": obj_id}, {"$set": update_dict})
    if result.matched_count == 0:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Employee not found")

    updated_emp = employees.find_one({"_id": obj_id})
    return serialize_employee(updated_emp)

# Restricted to admin only
@router.delete("/{employee_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_employee(
    employee_id: str,
    employees: Collection = Depends(get_employees_collection),
    current_user: dict = Depends(require_roles("admin")),
):
    obj_id = validate_object_id(employee_id)
    result = employees.delete_one({"_id": obj_id})
    if result.deleted_count == 0:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Employee not found")
