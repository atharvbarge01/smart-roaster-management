import calendar
from datetime import date
from typing import Optional

from app.services.scheduling.types import AvailInfo, RuleInfo

WEEKDAY_NAMES = ["MONDAY", "TUESDAY", "WEDNESDAY", "THURSDAY", "FRIDAY", "SATURDAY", "SUNDAY"]


def get_month_dates(year: int, month: int) -> list[date]:
    num_days = calendar.monthrange(year, month)[1]
    return [date(year, month, day) for day in range(1, num_days + 1)]


def weekday_name(d: date) -> str:
    return WEEKDAY_NAMES[d.weekday()]


def is_operating_day(rule: RuleInfo, target_date: date, holiday_dates: set[date]) -> bool:
    """Determine if a brand-process combination operates on target_date."""
    if rule.effective_from and target_date < rule.effective_from:
        return False
    if rule.effective_until and target_date > rule.effective_until:
        return False

    is_sunday = target_date.weekday() == 6
    is_saturday = target_date.weekday() == 5
    is_holiday = target_date in holiday_dates

    if is_holiday and not rule.public_holiday_working:
        return False

    if rule.operating_type == "WEEKDAYS_ONLY":
        if is_saturday or is_sunday:
            return False
        if is_holiday and not rule.public_holiday_working:
            return False
        return True

    if rule.operating_type == "DAILY_EXCEPT_HOLIDAYS":
        if is_holiday and not rule.public_holiday_working:
            return False
        if is_sunday and not rule.sunday_working:
            return False
        return True

    # ALL_DAYS
    if is_sunday and not rule.sunday_working:
        return False
    return True


def build_availability_map(availabilities: list[AvailInfo]) -> dict[tuple[int, date], AvailInfo]:
    """Return latest approved unavailability/off record per (employee_id, date)."""
    avail_map: dict[tuple[int, date], AvailInfo] = {}
    for a in availabilities:
        if a.approval_status == "APPROVED" and a.availability_type in {
            "PLANNED_LEAVE",
            "COMP_OFF",
            "UNAVAILABLE",
            "WEEKLY_OFF",
        }:
            avail_map[(a.employee_id, a.date)] = a
    return avail_map


def map_avail_to_entry_status(avail_type: str) -> str:
    if avail_type == "PLANNED_LEAVE":
        return "LEAVE"
    if avail_type == "COMP_OFF":
        return "COMP_OFF"
    if avail_type == "WEEKLY_OFF":
        return "WEEKLY_OFF"
    return "UNAVAILABLE"


def is_employee_available(emp_id: int, target_date: date, avail_map: dict[tuple[int, date], AvailInfo]) -> bool:
    return (emp_id, target_date) not in avail_map


def get_rule_for_date(
    rules: list[RuleInfo], brand_id: int, process_id: int, target_date: date
) -> Optional[RuleInfo]:
    candidates = [
        r
        for r in rules
        if r.brand_id == brand_id
        and r.process_id == process_id
        and r.effective_from <= target_date
        and (r.effective_until is None or target_date <= r.effective_until)
    ]
    if not candidates:
        return None
    candidates.sort(key=lambda r: r.effective_from, reverse=True)
    return candidates[0]

