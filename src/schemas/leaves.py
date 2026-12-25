from datetime import date, datetime
from typing import Literal, Optional
from pydantic import BaseModel, Field, field_validator, model_validator

LeaveType = Literal["casual", "sick", "earned"]
LeaveDuration = Literal["full_day", "first_half", "second_half"]
LeaveStatus = Literal["pending", "approved", "rejected", "cancelled"]

class LeaveCreate(BaseModel):
    leave_type: LeaveType = Field(..., examples=["casual"])
    duration: LeaveDuration = Field(default="full_day", examples=["full_day"])
    start_date: date = Field(..., examples=["2026-12-25"])
    end_date: date = Field(..., examples=["2026-12-27"])
    reason: str = Field(..., min_length=3, max_length=500, examples=["Family event"])

    @field_validator("reason")
    @classmethod
    def reason_not_blank(cls, v: str) -> str:
        cleaned = v.strip()
        if len(cleaned) < 3:
            raise ValueError("Reason must contain at least 3 non-whitespace characters")
        return cleaned

    @model_validator(mode="after")
    def validate_dates(self):
        if self.end_date < self.start_date:
            raise ValueError("end_date cannot be earlier than start_date")
        if self.duration in ("first_half", "second_half") and self.start_date != self.end_date:
            raise ValueError("Half-day leave (first_half or second_half) can only be applied for a single day (start_date must equal end_date)")
        return self

class LeaveReject(BaseModel):
    rejection_reason: str = Field(
        ...,
        min_length=3,
        max_length=500,
        description="Mandatory reason explaining why the leave request was rejected",
    )

class LeaveResponse(BaseModel):
    id: str
    employee_id: str
    leave_type: LeaveType
    duration: LeaveDuration
    start_date: date
    end_date: date
    total_days: float
    reason: str
    status: LeaveStatus
    created_at: datetime
    reviewed_by: Optional[str] = None
    reviewed_at: Optional[str] = None
    rejection_reason: Optional[str] = None

class LeaveBalanceResponse(BaseModel):
    employee_id: str
    sick: float
    casual: float
    earned: float