from typing import List  # noqa: UP035

from bson import ObjectId
from fastapi import APIRouter, HTTPException, status

from src.database import employees_collection
from src.schemas.employee import EmployeeCreate, EmployeeResponse, EmployeeUpdate

router = APIRouter(
    prefix="/employees",
    tags=["Employees"]
)

# # Temporary in-memory storage
# employees_db: List[dict]=[]
# current_id = 1
def serialize_employee(emp: dict) -> dict:
    """Convert MongoDB document _id to string id for Pydantic response."""
    emp["id"] = str(emp.pop("_id"))
    return emp

def validate_object_id(employee_id: str) -> ObjectId:
    """Validate and convert string ID to MongoDB ObjectId."""
    if not ObjectId.is_valid(employee_id):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid employee ID format"
        )
    return ObjectId(employee_id)

@router.post("/", response_model=EmployeeResponse, status_code=status.HTTP_201_CREATED)
def create_employee(employee: EmployeeCreate):
    # global current_id
    # new_employee = employee.model_dump()
    # new_employee["id"] = current_id
    # employees_db.append(new_employee)
    # current_id += 1
    # return new_employee
     # Prevent duplicate email registrations
    if employees_collection.find_one({"email": employee.email}):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="An employee with this email already exists"
        )

    new_employee = employee.model_dump()
    # date to ISO string for serialization
    new_employee["joining_date"] = new_employee["joining_date"].isoformat()

    result = employees_collection.insert_one(new_employee)
    created_emp = employees_collection.find_one({"_id": result.inserted_id})
    return serialize_employee(created_emp)


@router.get("/", response_model=List[EmployeeResponse])
def get_all_employees():
    employees = employees_collection.find()
    return [serialize_employee(emp) for emp in employees]

@router.get("/{employee_id}",response_model=EmployeeResponse)
def get_employee(employee_id: str):
    obj_id = validate_object_id(employee_id)
    emp = employees_collection.find_one({"_id": obj_id})
    
    if not emp:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Employee not found")
    return serialize_employee(emp)

@router.put("/{employee_id}", response_model=EmployeeResponse)
def update_employee(employee_id: str, updated_data: EmployeeUpdate):
    obj_id = validate_object_id(employee_id)
    update_dict = updated_data.model_dump(exclude_unset=True)

    if not update_dict:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="No fields provided for update"
        )

    if "joining_date" in update_dict and update_dict["joining_date"] is not None:
        update_dict["joining_date"] = update_dict["joining_date"].isoformat()

    result = employees_collection.update_one(
        {"_id": obj_id},
        {"$set": update_dict}
    )

    if result.matched_count == 0:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Employee not found")

    updated_emp = employees_collection.find_one({"_id": obj_id})
    return serialize_employee(updated_emp)

@router.delete("/{employee_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_employee(employee_id: str):
    obj_id = validate_object_id(employee_id)
    result = employees_collection.delete_one({"_id": obj_id})
    
    if result.deleted_count == 0:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Employee not found")
    return