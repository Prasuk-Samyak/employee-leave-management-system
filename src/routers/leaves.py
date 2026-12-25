from datetime import datetime, timezone
from typing import List
from bson import ObjectId
from fastapi import APIRouter, Depends, HTTPException, status
from pymongo.collection import Collection
from src.auth.dependencies import get_current_active_user, require_roles
from src.database import get_employees_collection, get_leave_balances_collection, get_leave_requests_collection
from src.routers.auth import DEFAULT_LEAVE_BALANCES
from src.schemas.leaves import LeaveBalanceResponse, LeaveCreate, LeaveResponse

router = APIRouter(prefix="/leaves", tags=["Leaves"])

def serialize_leave(doc: dict) -> dict:
    doc["id"] = str(doc.pop("_id"))
    doc.setdefault("duration", "full_day")
    return doc

def validate_object_id(leave_id: str) -> ObjectId:
    if not ObjectId.is_valid(leave_id):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid leave ID format",
        )
    return ObjectId(leave_id)

def get_or_init_balance(employee_id: str, leave_balances: Collection) -> dict:
    balance = leave_balances.find_one({"employee_id": employee_id})
    if not balance:
        balance = {
            "employee_id": employee_id,
            "sick": DEFAULT_LEAVE_BALANCES["sick"],
            "casual": DEFAULT_LEAVE_BALANCES["casual"],
            "earned": DEFAULT_LEAVE_BALANCES["earned"],
        }
        leave_balances.insert_one(balance)
    return balance

def check_overlap(
    leaves: Collection,
    employee_id: str,
    start_iso: str,
    end_iso: str,
    requested_duration: str,
) -> None:
    existing_leaves = list(leaves.find({
        "employee_id": employee_id,
        "status": {"$in": ["pending", "approved"]},
        "start_date": {"$lte": end_iso},
        "end_date": {"$gte": start_iso},
    }))

    for existing in existing_leaves:
        existing_duration = existing.get("duration", "full_day")
        if (
            requested_duration in ("first_half", "second_half")
            and existing_duration in ("first_half", "second_half")
            and requested_duration != existing_duration
        ):
            continue

        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=(
                f"Leave request ({requested_duration}) overlaps with an existing "
                f"{existing['status']} {existing_duration} leave "
                f"({existing['start_date']} to {existing['end_date']})"
            ),
        )

# 1. Submit a new leave request (Any active user)
@router.post("", response_model=LeaveResponse, status_code=status.HTTP_201_CREATED)
def apply_leave(
    payload: LeaveCreate,
    leaves: Collection = Depends(get_leave_requests_collection),
    leave_balances: Collection = Depends(get_leave_balances_collection),
    current_user: dict = Depends(get_current_active_user),
):
    today = datetime.now(timezone.utc).date()
    if payload.start_date < today:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="start_date cannot be in the past",
        )

    start_iso = payload.start_date.isoformat()
    end_iso = payload.end_date.isoformat()

    check_overlap(leaves, current_user["id"], start_iso, end_iso, payload.duration)

    if payload.duration in ("first_half", "second_half"):
        total_days = 0.5
    else:
        total_days = float((payload.end_date - payload.start_date).days + 1)

    balance = get_or_init_balance(current_user["id"], leave_balances)
    available_days = float(balance.get(payload.leave_type, 0.0))
    
     # Account for days already reserved in other pending requests of the same type
    pending_same_type = leaves.find(
        {
            "employee_id": current_user["id"],
            "leave_type": payload.leave_type,
            "status": "pending",
        }
    )
    
    pending_days = sum(float(item.get("total_days", 0.0)) for item in pending_same_type)
    effective_available = available_days - pending_days
    
    if effective_available < total_days:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=(
                f"Insufficient {payload.leave_type} leave balance. "
                f"Available: {available_days} day(s), Pending: {pending_days} day(s), "
                f"Requested: {total_days} day(s)"
            ),
        )

    leave_doc = {
        "employee_id": current_user["id"],
        "leave_type": payload.leave_type,
        "duration": payload.duration,
        "start_date": start_iso,
        "end_date": end_iso,
        "total_days": total_days,
        "reason": payload.reason,
        "status": "pending",
        "created_at": datetime.now(timezone.utc).isoformat(),
    }

    result = leaves.insert_one(leave_doc)

    update_res = leave_balances.update_one(
        {"employee_id": current_user["id"]},
        {"$inc": {payload.leave_type: -total_days}},
    )
    if update_res.modified_count == 0:
        leaves.delete_one({"_id": result.inserted_id})
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to update leave balance",
        )

    created_leave = leaves.find_one({"_id": result.inserted_id})
    return serialize_leave(created_leave)

# 2. Return current user's available leave balances
@router.get("/balances/me", response_model=LeaveBalanceResponse)
def get_my_leave_balances(
    leave_balances: Collection = Depends(get_leave_balances_collection),
    current_user: dict = Depends(get_current_active_user),
):
    balance = get_or_init_balance(current_user["id"], leave_balances)
    return {
        "employee_id": current_user["id"],
        "sick": float(balance["sick"]),
        "casual": float(balance["casual"]),
        "earned": float(balance["earned"]),
    }

# 3. Employee: View own leave requests
@router.get("/my-requests", response_model=List[LeaveResponse])
def get_my_leave_requests(
    leaves: Collection = Depends(get_leave_requests_collection),
    current_user: dict = Depends(get_current_active_user),
):
    cursor = leaves.find({"employee_id": current_user["id"]}).sort("created_at", -1)
    return [serialize_leave(doc) for doc in cursor]

# 4. Manager only: View leave requests submitted by their direct reports
@router.get("/team", response_model=List[LeaveResponse])
def get_team_leave_requests(
    leaves: Collection = Depends(get_leave_requests_collection),
    employees: Collection = Depends(get_employees_collection),
    current_user: dict = Depends(require_roles("manager")),
):
    direct_reports = list(employees.find({"manager_id": current_user["id"]}, {"_id": 1}))
    report_ids = [str(emp["_id"]) for emp in direct_reports]

    if not report_ids:
        return []

    cursor = leaves.find({"employee_id": {"$in": report_ids}}).sort("created_at", -1)
    return [serialize_leave(doc) for doc in cursor]

# 5. Admin only: View all leave requests across the organization
@router.get("", response_model=List[LeaveResponse])
def get_all_leave_requests(
    leaves: Collection = Depends(get_leave_requests_collection),
    current_user: dict = Depends(require_roles("admin")),
):
    cursor = leaves.find().sort("created_at", -1)
    return [serialize_leave(doc) for doc in cursor]

# 6. Owner, Direct Manager, or Admin: View a specific leave request by ID
@router.get("/{leave_id}", response_model=LeaveResponse)
def get_leave_by_id(
    leave_id: str,
    leaves: Collection = Depends(get_leave_requests_collection),
    employees: Collection = Depends(get_employees_collection),
    current_user: dict = Depends(get_current_active_user),
):
    obj_id = validate_object_id(leave_id)
    leave = leaves.find_one({"_id": obj_id})
    if not leave:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Leave request not found")

    role = current_user.get("role", "employee")
    is_owner = leave["employee_id"] == current_user["id"]

    is_direct_manager = False
    if role == "manager" and ObjectId.is_valid(leave["employee_id"]):
        applicant = employees.find_one({"_id": ObjectId(leave["employee_id"])})
        if applicant and applicant.get("manager_id") == current_user["id"]:
            is_direct_manager = True

    if not (role == "admin" or is_owner or is_direct_manager):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You are not authorized to view this leave request",
        )

    return serialize_leave(leave)

# 7. Owner only: Cancel a pending leave request & restore deducted balance
@router.patch("/{leave_id}/cancel", response_model=LeaveResponse)
def cancel_leave_request(
    leave_id: str,
    leaves: Collection = Depends(get_leave_requests_collection),
    leave_balances: Collection = Depends(get_leave_balances_collection),
    current_user: dict = Depends(get_current_active_user),
):
    obj_id = validate_object_id(leave_id)
    leave = leaves.find_one({"_id": obj_id})
    if not leave:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Leave request not found")

    if leave["employee_id"] != current_user["id"]:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You can only cancel your own leave requests",
        )

    if leave["status"] != "pending":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Cannot cancel a leave request with status '{leave['status']}'",
        )

    leaves.update_one({"_id": obj_id}, {"$set": {"status": "cancelled"}})

    leave_balances.update_one(
        {"employee_id": current_user["id"]},
        {"$inc": {leave["leave_type"]: float(leave["total_days"])}},
    )

    updated_leave = leaves.find_one({"_id": obj_id})
    return serialize_leave(updated_leave)
