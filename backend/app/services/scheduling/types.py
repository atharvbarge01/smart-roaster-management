from dataclasses import dataclass, field
from datetime import date, time
from typing import Optional


@dataclass
class EmpInfo:
    id: int
    full_name: str
    pod_id: Optional[int]
    employment_status: str
    max_working_days_per_week: int
    preferred_weekly_off: str
    availability_status: str


@dataclass
class BrandInfo:
    id: int
    name: str
    active_status: bool


@dataclass
class ProcessInfo:
    id: int
    name: str
    code: str
    active_status: bool


@dataclass
class AssignmentInfo:
    employee_id: int
    brand_id: int
    process_id: int
    start_date: date
    end_date: Optional[date]
    assignment_type: str
    active_status: bool


@dataclass
class RuleInfo:
    brand_id: int
    process_id: int
    operating_type: str
    sunday_working: bool
    public_holiday_working: bool
    min_staff_required: int
    max_staff_required: Optional[int]
    shift_start_time: time
    shift_end_time: time
    effective_from: date
    effective_until: Optional[date]


@dataclass
class AvailInfo:
    employee_id: int
    date: date
    availability_type: str
    reason: Optional[str]
    approval_status: str


@dataclass
class EntryData:
    employee_id: int
    date: date
    brand_id: Optional[int]
    process_id: Optional[int]
    shift_start: Optional[time]
    shift_end: Optional[time]
    assignment_status: str  # WORKING, WEEKLY_OFF, LEAVE, COMP_OFF, HOLIDAY, UNAVAILABLE
    is_manually_edited: bool = False
    notes: Optional[str] = None


@dataclass
class ConflictData:
    date: date
    employee_id: Optional[int]
    brand_id: Optional[int]
    process_id: Optional[int]
    conflict_type: str
    severity: str  # CRITICAL, HIGH, MEDIUM, LOW
    description: str
    suggested_resolution: str
    ai_explanation: Optional[str] = None


@dataclass
class ScheduleInput:
    month: int
    year: int
    employees: list[EmpInfo]
    brands: list[BrandInfo]
    processes: list[ProcessInfo]
    assignments: list[AssignmentInfo]
    rules: list[RuleInfo]
    availabilities: list[AvailInfo]
    holiday_dates: set[date]


@dataclass
class ScheduleResult:
    entries: list[EntryData] = field(default_factory=list)
    conflicts: list[ConflictData] = field(default_factory=list)
    is_valid: bool = True
    solver_used: str = "OR-Tools CP-SAT"
    stats: dict = field(default_factory=dict)

