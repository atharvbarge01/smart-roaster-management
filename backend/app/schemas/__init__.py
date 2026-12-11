from datetime import date, datetime, time
from typing import Optional

from pydantic import BaseModel, ConfigDict, EmailStr, Field


# --- Pods ---
class PodBase(BaseModel):
    name: str = Field(..., min_length=2, max_length=100)
    pod_lead_employee_id: Optional[int] = None
    description: Optional[str] = None


class PodCreate(PodBase):
    pass


class PodUpdate(BaseModel):
    name: Optional[str] = Field(None, min_length=2, max_length=100)
    pod_lead_employee_id: Optional[int] = None
    description: Optional[str] = None


class PodOut(PodBase):
    model_config = ConfigDict(from_attributes=True)
    id: int
    pod_lead_name: Optional[str] = None
    employee_count: int = 0


# --- Employees ---
class EmployeeBase(BaseModel):
    employee_code: str = Field(..., min_length=2, max_length=30)
    full_name: str = Field(..., min_length=2, max_length=120)
    email: EmailStr
    phone: Optional[str] = None
    designation: str = Field(..., min_length=2, max_length=100)
    pod_id: Optional[int] = None
    employment_status: str = "ACTIVE"
    joining_date: date
    max_working_days_per_week: int = Field(6, ge=1, le=7)
    preferred_weekly_off: str = "SUNDAY"
    skills: Optional[str] = None
    availability_status: str = "AVAILABLE"


class EmployeeCreate(EmployeeBase):
    pass


class EmployeeUpdate(BaseModel):
    employee_code: Optional[str] = None
    full_name: Optional[str] = None
    email: Optional[EmailStr] = None
    phone: Optional[str] = None
    designation: Optional[str] = None
    pod_id: Optional[int] = None
    employment_status: Optional[str] = None
    joining_date: Optional[date] = None
    max_working_days_per_week: Optional[int] = Field(None, ge=1, le=7)
    preferred_weekly_off: Optional[str] = None
    skills: Optional[str] = None
    availability_status: Optional[str] = None


class EmployeeOut(EmployeeBase):
    model_config = ConfigDict(from_attributes=True)
    id: int
    pod_name: Optional[str] = None


# --- Brands ---
class BrandBase(BaseModel):
    name: str = Field(..., min_length=2, max_length=120)
    description: Optional[str] = None
    active_status: bool = True


class BrandCreate(BrandBase):
    pass


class BrandUpdate(BaseModel):
    name: Optional[str] = Field(None, min_length=2, max_length=120)
    description: Optional[str] = None
    active_status: Optional[bool] = None


class BrandOut(BrandBase):
    model_config = ConfigDict(from_attributes=True)
    id: int


# --- Processes ---
class ProcessBase(BaseModel):
    name: str = Field(..., min_length=2, max_length=120)
    code: str = Field(..., min_length=2, max_length=20)
    description: Optional[str] = None
    active_status: bool = True


class ProcessCreate(ProcessBase):
    pass


class ProcessUpdate(BaseModel):
    name: Optional[str] = Field(None, min_length=2, max_length=120)
    code: Optional[str] = Field(None, min_length=2, max_length=20)
    description: Optional[str] = None
    active_status: Optional[bool] = None


class ProcessOut(ProcessBase):
    model_config = ConfigDict(from_attributes=True)
    id: int


# --- Assignments ---
class AssignmentBase(BaseModel):
    employee_id: int
    brand_id: int
    process_id: int
    start_date: date
    end_date: Optional[date] = None
    assignment_type: str = "PRIMARY"
    active_status: bool = True


class AssignmentCreate(AssignmentBase):
    pass


class AssignmentUpdate(BaseModel):
    start_date: Optional[date] = None
    end_date: Optional[date] = None
    assignment_type: Optional[str] = None
    active_status: Optional[bool] = None


class AssignmentOut(AssignmentBase):
    model_config = ConfigDict(from_attributes=True)
    id: int
    employee_name: Optional[str] = None
    brand_name: Optional[str] = None
    process_name: Optional[str] = None
    process_code: Optional[str] = None


# --- Operating Rules ---
class OperatingRuleBase(BaseModel):
    brand_id: int
    process_id: int
    operating_type: str = "ALL_DAYS"  # ALL_DAYS, DAILY_EXCEPT_HOLIDAYS, WEEKDAYS_ONLY
    sunday_working: bool = True
    public_holiday_working: bool = True
    min_staff_required: int = Field(1, ge=1)
    max_staff_required: Optional[int] = Field(None, ge=1)
    shift_start_time: time = time(9, 0)
    shift_end_time: time = time(18, 0)
    effective_from: date
    effective_until: Optional[date] = None


class OperatingRuleCreate(OperatingRuleBase):
    pass


class OperatingRuleUpdate(BaseModel):
    operating_type: Optional[str] = None
    sunday_working: Optional[bool] = None
    public_holiday_working: Optional[bool] = None
    min_staff_required: Optional[int] = Field(None, ge=1)
    max_staff_required: Optional[int] = Field(None, ge=1)
    shift_start_time: Optional[time] = None
    shift_end_time: Optional[time] = None
    effective_from: Optional[date] = None
    effective_until: Optional[date] = None


class OperatingRuleOut(OperatingRuleBase):
    model_config = ConfigDict(from_attributes=True)
    id: int
    brand_name: Optional[str] = None
    process_name: Optional[str] = None
    process_code: Optional[str] = None


# --- Availability ---
class AvailabilityBase(BaseModel):
    employee_id: int
    date: date
    availability_type: str  # AVAILABLE, WEEKLY_OFF, PLANNED_LEAVE, COMP_OFF, UNAVAILABLE
    reason: Optional[str] = None
    approval_status: str = "APPROVED"


class AvailabilityCreate(AvailabilityBase):
    pass


class AvailabilityUpdate(BaseModel):
    availability_type: Optional[str] = None
    reason: Optional[str] = None
    approval_status: Optional[str] = None


class AvailabilityOut(AvailabilityBase):
    model_config = ConfigDict(from_attributes=True)
    id: int
    created_at: datetime
    employee_name: Optional[str] = None


# --- Public Holidays ---
class PublicHolidayBase(BaseModel):
    holiday_name: str = Field(..., min_length=2, max_length=120)
    holiday_date: date
    applicable_location: str = "ALL"
    description: Optional[str] = None


class PublicHolidayCreate(PublicHolidayBase):
    pass


class PublicHolidayOut(PublicHolidayBase):
    model_config = ConfigDict(from_attributes=True)
    id: int


# --- Rosters & Entries & Conflicts ---
class RosterGenerateRequest(BaseModel):
    month: int = Field(..., ge=1, le=12)
    year: int = Field(..., ge=2024, le=2035)
    created_by: str = "Operations Manager"
    overwrite_existing: bool = True


class RosterEntryUpdate(BaseModel):
    brand_id: Optional[int] = None
    process_id: Optional[int] = None
    shift_start: Optional[time] = None
    shift_end: Optional[time] = None
    assignment_status: Optional[str] = None
    notes: Optional[str] = None
    allow_override: bool = False


class RosterEntryOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    roster_id: int
    employee_id: int
    employee_name: Optional[str] = None
    pod_id: Optional[int] = None
    pod_name: Optional[str] = None
    date: date
    brand_id: Optional[int] = None
    brand_name: Optional[str] = None
    process_id: Optional[int] = None
    process_name: Optional[str] = None
    process_code: Optional[str] = None
    shift_start: Optional[time] = None
    shift_end: Optional[time] = None
    assignment_status: str
    is_manually_edited: bool
    notes: Optional[str] = None


class ConflictOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    roster_id: int
    date: date
    employee_id: Optional[int] = None
    employee_name: Optional[str] = None
    brand_id: Optional[int] = None
    brand_name: Optional[str] = None
    process_id: Optional[int] = None
    process_name: Optional[str] = None
    conflict_type: str
    severity: str
    description: str
    suggested_resolution: str
    ai_explanation: Optional[str] = None
    resolution_status: str


class ConflictResolveRequest(BaseModel):
    resolution_action: str = "MARK_RESOLVED"  # MARK_RESOLVED, REASSIGN_EMPLOYEE, UPDATE_ENTRY
    replacement_employee_id: Optional[int] = None
    entry_id: Optional[int] = None
    notes: Optional[str] = None


class RosterOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    month: int
    year: int
    status: str
    generated_at: datetime
    last_updated_at: datetime
    created_by: str
    summary_notes: Optional[str] = None
    total_entries: int = 0
    open_conflicts: int = 0


class RosterDetailOut(RosterOut):
    entries: list[RosterEntryOut] = []
    conflicts: list[ConflictOut] = []
    stats: dict = {}


class AvailabilityChangeRequest(BaseModel):
    employee_id: int
    date: date
    availability_type: str = "UNAVAILABLE"  # UNAVAILABLE, PLANNED_LEAVE, COMP_OFF
    reason: Optional[str] = "Unexpected unavailability"
    replacement_employee_id: Optional[int] = None
    apply_replacement: bool = False

