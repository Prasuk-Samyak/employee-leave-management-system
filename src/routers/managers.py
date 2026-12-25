from datetime import datetime, timezone
from typing import List
from bson import ObjectId
from fastapi import APIRouter, Depends, HTTPException, status
from pymongo import ReturnDocument
from pymongo.collection import Collection
from src.auth.dependencies import require_roles
from src.database import (
    get_employees_collection,
    get_leave_balances_collection,
    get_leave_requests_collection,
)
from src.routers.leaves import get_or_init_balance, serialize_leave, validate_object_id
from src.schemas.leaves import LeaveReject, LeaveResponse

router = APIRouter(prefix="/manager/leaves", tags=["Manager Approvals"])


def verify_team_leave_access(
    leave_id: str,
    leaves: Collection,
    employees: Collection,
    current_manager: dict,
) -> tuple[ObjectId, dict]:
    obj_id = validate_object_id(leave_id)
    leave = leaves.find_one({"_id": obj_id})
    if not leave:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Leave request not found",
        )

    # Prevent self-approval even if a manager has a manager_id
    if leave["employee_id"] == current_manager["id"]:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You cannot approve or reject your own leave request",
        )

    if not ObjectId.is_valid(leave["employee_id"]):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid employee reference on leave request",
        )

    applicant = employees.find_one({"_id": ObjectId(leave["employee_id"])})
    if not applicant or applicant.get("manager_id") != current_manager["id"]:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Not authorized: employee is not in your reporting team",
        )

    return obj_id, leave


# 1. View all pending leave requests from the manager's team
@router.get("/pending", response_model=List[LeaveResponse])
def get_pending_team_leaves(
    leaves: Collection = Depends(get_leave_requests_collection),
    employees: Collection = Depends(get_employees_collection),
    current_user: dict = Depends(require_roles("manager")),
):
    direct_reports = list(employees.find({"manager_id": current_user["id"]}, {"_id": 1}))
    report_ids = [str(emp["_id"]) for emp in direct_reports]

    if not report_ids:
        return []

    cursor = leaves.find(
        {
            "employee_id": {"$in": report_ids},
            "status": "pending",
        }
    ).sort("created_at", 1)

    return [serialize_leave(doc) for doc in cursor]


# 2. Approve a pending team leave request & atomically deduct leave balance
@router.patch("/{leave_id}/approve", response_model=LeaveResponse)
def approve_leave_request(
    leave_id: str,
    leaves: Collection = Depends(get_leave_requests_collection),
    employees: Collection = Depends(get_employees_collection),
    leave_balances: Collection = Depends(get_leave_balances_collection),
    current_user: dict = Depends(require_roles("manager")),
):
    obj_id, leave = verify_team_leave_access(leave_id, leaves, employees, current_user)

    if leave["status"] != "pending":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Cannot approve leave request with status '{leave['status']}'",
        )

    employee_id = leave["employee_id"]
    leave_type = leave["leave_type"]
    total_days = float(leave["total_days"])

    # Ensure balance document exists before atomic deduction
    get_or_init_balance(employee_id, leave_balances)

    # Step 1: Atomically claim the leave transition from 'pending' -> 'approved'
    now_iso = datetime.now(timezone.utc).isoformat()
    approved_leave = leaves.find_one_and_update(
        {"_id": obj_id, "status": "pending"},
        {
            "$set": {
                "status": "approved",
                "reviewed_by": current_user["id"],
                "reviewed_at": now_iso,
            }
        },
        return_document=ReturnDocument.AFTER,
    )

    if not approved_leave:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Leave request is no longer pending (it may have been cancelled or already reviewed)",
        )

    # Step 2: Atomically deduct balance ONLY if remaining balance >= total_days (prevents negative balance)
    updated_balance = leave_balances.find_one_and_update(
        {
            "employee_id": employee_id,
            leave_type: {"$gte": total_days},
        },
        {"$inc": {leave_type: -total_days}},
        return_document=ReturnDocument.AFTER,
    )

    # Compensating rollback if concurrent approvals exhausted the balance
    if not updated_balance:
        leaves.update_one(
            {"_id": obj_id},
            {
                "$set": {"status": "pending"},
                "$unset": {"reviewed_by": "", "reviewed_at": ""},
            },
        )
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Insufficient {leave_type} leave balance to approve {total_days} day(s)",
        )

    return serialize_leave(approved_leave)


# 3. Reject a pending team leave request with a mandatory rejection reason
@router.patch("/{leave_id}/reject", response_model=LeaveResponse)
def reject_leave_request(
    leave_id: str,
    payload: LeaveReject,
    leaves: Collection = Depends(get_leave_requests_collection),
    employees: Collection = Depends(get_employees_collection),
    current_user: dict = Depends(require_roles("manager")),
):
    obj_id, leave = verify_team_leave_access(leave_id, leaves, employees, current_user)

    if leave["status"] != "pending":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Cannot reject leave request with status '{leave['status']}'",
        )

    reason_cleaned = payload.rejection_reason.strip()
    if len(reason_cleaned) < 3:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Rejection reason must contain at least 3 non-whitespace characters",
        )

    now_iso = datetime.now(timezone.utc).isoformat()
    rejected_leave = leaves.find_one_and_update(
        {"_id": obj_id, "status": "pending"},
        {
            "$set": {
                "status": "rejected",
                "reviewed_by": current_user["id"],
                "reviewed_at": now_iso,
                "rejection_reason": reason_cleaned,
            }
        },
        return_document=ReturnDocument.AFTER,
    )

    if not rejected_leave:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Leave request is no longer pending (it may have been cancelled or already reviewed)",
        )

    return serialize_leave(rejected_leave)
