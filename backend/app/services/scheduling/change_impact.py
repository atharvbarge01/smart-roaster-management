from typing import Optional

from app.services.scheduling.calendar import build_availability_map, is_employee_available
from app.services.scheduling.types import EntryData, ScheduleInput


def find_backup_candidates(
    data: ScheduleInput,
    entries: list[EntryData],
    target_date,
    brand_id: Optional[int],
    process_id: Optional[int],
    exclude_employee_id: int,
) -> list[dict]:
    """Find eligible, available employees who can cover (brand_id, process_id) on target_date."""
    if not brand_id or not process_id:
        return []

    avail_map = build_availability_map(data.availabilities)
    emp_by_id = {e.id: e for e in data.employees if e.employment_status == "ACTIVE"}

    # Who is already working on target_date?
    working_today = {
        e.employee_id
        for e in entries
        if e.date == target_date and e.assignment_status == "WORKING"
    }

    # Weekly counts for target_date's ISO week
    target_wk = target_date.isocalendar()
    week_counts: dict[int, int] = {}
    for e in entries:
        if e.assignment_status == "WORKING":
            ec = e.date.isocalendar()
            if (ec.year, ec.week) == (target_wk.year, target_wk.week):
                week_counts[e.employee_id] = week_counts.get(e.employee_id, 0) + 1

    candidates = []
    seen_emp_ids = set()

    # First priority: employees explicitly assigned to this (brand, process)
    for a in data.assignments:
        if not a.active_status or a.employee_id == exclude_employee_id:
            continue
        if a.brand_id == brand_id and a.process_id == process_id and a.employee_id in emp_by_id:
            emp = emp_by_id[a.employee_id]
            if (
                emp.id not in working_today
                and is_employee_available(emp.id, target_date, avail_map)
                and week_counts.get(emp.id, 0) < emp.max_working_days_per_week
            ):
                seen_emp_ids.add(emp.id)
                candidates.append(
                    {
                        "employee_id": emp.id,
                        "full_name": emp.full_name,
                        "match_type": f"Assigned ({a.assignment_type})",
                        "weekly_days_worked": week_counts.get(emp.id, 0),
                        "max_working_days_per_week": emp.max_working_days_per_week,
                    }
                )

    # Second priority: cross-trained employees assigned to same process on another brand
    for a in data.assignments:
        if not a.active_status or a.employee_id == exclude_employee_id or a.employee_id in seen_emp_ids:
            continue
        if a.process_id == process_id and a.employee_id in emp_by_id:
            emp = emp_by_id[a.employee_id]
            if (
                emp.id not in working_today
                and is_employee_available(emp.id, target_date, avail_map)
                and week_counts.get(emp.id, 0) < emp.max_working_days_per_week
            ):
                seen_emp_ids.add(emp.id)
                candidates.append(
                    {
                        "employee_id": emp.id,
                        "full_name": emp.full_name,
                        "match_type": "Cross-Brand Process Match",
                        "weekly_days_worked": week_counts.get(emp.id, 0),
                        "max_working_days_per_week": emp.max_working_days_per_week,
                    }
                )

    candidates.sort(key=lambda c: (0 if "Assigned" in c["match_type"] else 1, c["weekly_days_worked"]))
    return candidates[:8]

