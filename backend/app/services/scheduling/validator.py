from collections import defaultdict
from datetime import date, timedelta

from app.services.scheduling.calendar import (
    build_availability_map,
    get_month_dates,
    get_rule_for_date,
    is_operating_day,
)
from app.services.scheduling.explainer import generate_conflict_explanation
from app.services.scheduling.types import ConflictData, EntryData, ScheduleInput


def _has_active_assignment_on_date(assignments, emp_id: int, brand_id: int, process_id: int, d: date) -> bool:
    return any(
        a.active_status
        and a.employee_id == emp_id
        and a.brand_id == brand_id
        and a.process_id == process_id
        and a.start_date <= d
        and (a.end_date is None or d <= a.end_date)
        for a in assignments
    )


def validate_roster(data: ScheduleInput, entries: list[EntryData]) -> list[ConflictData]:
    """Independently validate a roster against all hard constraints and operating rules."""
    conflicts: list[ConflictData] = []
    dates = get_month_dates(data.year, data.month)
    avail_map = build_availability_map(data.availabilities)

    emp_by_id = {e.id: e for e in data.employees}
    brand_by_id = {b.id: b for b in data.brands}
    proc_by_id = {p.id: p for p in data.processes}

    working_entries = [e for e in entries if e.assignment_status == "WORKING"]

    emp_day_entries: dict[tuple[int, date], list[EntryData]] = defaultdict(list)
    emp_week_days: dict[tuple[int, tuple[int, int]], set[date]] = defaultdict(set)
    emp_worked_dates: dict[int, set[date]] = defaultdict(set)
    bp_day_entries: dict[tuple[date, int, int], list[EntryData]] = defaultdict(list)

    for entry in working_entries:
        emp_day_entries[(entry.employee_id, entry.date)].append(entry)
        iso_cal = entry.date.isocalendar()
        emp_week_days[(entry.employee_id, (iso_cal.year, iso_cal.week))].add(entry.date)
        emp_worked_dates[entry.employee_id].add(entry.date)
        if entry.brand_id and entry.process_id:
            bp_day_entries[(entry.date, entry.brand_id, entry.process_id)].append(entry)

        emp = emp_by_id.get(entry.employee_id)
        brand = brand_by_id.get(entry.brand_id) if entry.brand_id else None
        proc = proc_by_id.get(entry.process_id) if entry.process_id else None
        emp_name = emp.full_name if emp else f"Employee #{entry.employee_id}"
        b_name = brand.name if brand else "Unknown Brand"
        p_name = proc.name if proc else "Unknown Process"

        # 0. Missing brand/process on WORKING entry
        if not entry.brand_id or not entry.process_id:
            c = ConflictData(
                date=entry.date,
                employee_id=entry.employee_id,
                brand_id=entry.brand_id,
                process_id=entry.process_id,
                conflict_type="UNAVAILABLE_ASSIGNMENT",
                severity="HIGH",
                description=f"{emp_name} is marked WORKING on {entry.date} without a valid brand and process.",
                suggested_resolution="Assign a valid brand and process or change status to WEEKLY_OFF.",
            )
            c.ai_explanation = generate_conflict_explanation(c, emp_name, b_name, p_name)
            conflicts.append(c)
            continue

        # 1. Inactive brand/process/employee check
        if (emp and emp.employment_status != "ACTIVE") or (brand and not brand.active_status) or (proc and not proc.active_status):
            c = ConflictData(
                date=entry.date,
                employee_id=entry.employee_id,
                brand_id=entry.brand_id,
                process_id=entry.process_id,
                conflict_type="INACTIVE_ENTITY_ASSIGNMENT",
                severity="HIGH",
                description=f"{emp_name} is scheduled for {b_name} ({p_name}) on {entry.date}, but one of the entities is inactive.",
                suggested_resolution="Reassign to an active employee/brand/process or mark the day as off.",
            )
            c.ai_explanation = generate_conflict_explanation(c, emp_name, b_name, p_name)
            conflicts.append(c)

        # 2. Employee global availability_status check
        if emp and emp.availability_status != "AVAILABLE":
            c = ConflictData(
                date=entry.date,
                employee_id=entry.employee_id,
                brand_id=entry.brand_id,
                process_id=entry.process_id,
                conflict_type="UNAVAILABLE_ASSIGNMENT",
                severity="CRITICAL",
                description=f"{emp_name} is scheduled on {entry.date} ({b_name} - {p_name}) while global availability is {emp.availability_status}.",
                suggested_resolution=f"Remove {emp_name} from this shift and assign an available backup.",
            )
            c.ai_explanation = generate_conflict_explanation(c, emp_name, b_name, p_name)
            conflicts.append(c)

        # 3. Unassigned / unauthorized / out-of-date brand-process check
        if not _has_active_assignment_on_date(data.assignments, entry.employee_id, entry.brand_id, entry.process_id, entry.date):
            c = ConflictData(
                date=entry.date,
                employee_id=entry.employee_id,
                brand_id=entry.brand_id,
                process_id=entry.process_id,
                conflict_type="UNAVAILABLE_ASSIGNMENT",
                severity="HIGH",
                description=f"{emp_name} is scheduled for {b_name} ({p_name}) on {entry.date} without an active effective assignment.",
                suggested_resolution="Assign an eligible employee mapped to this brand and process for this date.",
            )
            c.ai_explanation = generate_conflict_explanation(c, emp_name, b_name, p_name)
            conflicts.append(c)

        # 4. Leave / Comp-Off / Unavailability check
        if (entry.employee_id, entry.date) in avail_map:
            avail = avail_map[(entry.employee_id, entry.date)]
            if avail.availability_type == "PLANNED_LEAVE":
                c_type, label = "LEAVE_CONFLICT", "approved planned leave"
            elif avail.availability_type == "COMP_OFF":
                c_type, label = "COMP_OFF_CONFLICT", "approved comp-off"
            else:
                c_type, label = "UNAVAILABLE_ASSIGNMENT", f"marked {avail.availability_type.lower()}"
            c = ConflictData(
                date=entry.date,
                employee_id=entry.employee_id,
                brand_id=entry.brand_id,
                process_id=entry.process_id,
                conflict_type=c_type,
                severity="CRITICAL",
                description=f"{emp_name} is scheduled to work on {entry.date} ({b_name} - {p_name}) despite having {label}.",
                suggested_resolution=f"Remove {emp_name} from this shift and assign an available backup employee.",
            )
            c.ai_explanation = generate_conflict_explanation(c, emp_name, b_name, p_name)
            conflicts.append(c)

        # 5. Closed day / unconfigured operating rule check
        rule = get_rule_for_date(data.rules, entry.brand_id, entry.process_id, entry.date)
        if not rule or not is_operating_day(rule, entry.date, data.holiday_dates):
            c = ConflictData(
                date=entry.date,
                employee_id=entry.employee_id,
                brand_id=entry.brand_id,
                process_id=entry.process_id,
                conflict_type="CLOSED_DAY_SCHEDULED",
                severity="HIGH",
                description=f"{emp_name} is scheduled on {entry.date} for {b_name} ({p_name}), which is a non-operating day.",
                suggested_resolution="Convert this entry to HOLIDAY or WEEKLY_OFF.",
            )
            c.ai_explanation = generate_conflict_explanation(c, emp_name, b_name, p_name)
            conflicts.append(c)

    # 6. Double booking check
    for (emp_id, d), day_entries in emp_day_entries.items():
        if len(day_entries) > 1:
            emp_name = emp_by_id[emp_id].full_name if emp_id in emp_by_id else f"Employee #{emp_id}"
            c = ConflictData(
                date=d,
                employee_id=emp_id,
                brand_id=day_entries[0].brand_id,
                process_id=day_entries[0].process_id,
                conflict_type="DOUBLE_BOOKING",
                severity="CRITICAL",
                description=f"{emp_name} is double-booked with {len(day_entries)} simultaneous shifts on {d}.",
                suggested_resolution="Keep only one assignment for this employee on this date and reassign the other.",
            )
            c.ai_explanation = generate_conflict_explanation(c, emp_name, None, None)
            conflicts.append(c)

    # 7. Working limit & weekly-off violation check (ISO week + rolling 7-day window)
    flagged_emp_weeks: set[tuple[int, date]] = set()
    for (emp_id, wk), worked_dates in emp_week_days.items():
        emp = emp_by_id.get(emp_id)
        if not emp:
            continue
        if len(worked_dates) > emp.max_working_days_per_week:
            sample_date = max(worked_dates)
            flagged_emp_weeks.add((emp_id, sample_date))
            c_type = "WEEKLY_OFF_VIOLATION" if len(worked_dates) == 7 else "WORKING_LIMIT_VIOLATION"
            c = ConflictData(
                date=sample_date,
                employee_id=emp_id,
                brand_id=None,
                process_id=None,
                conflict_type=c_type,
                severity="HIGH",
                description=f"{emp.full_name} is scheduled for {len(worked_dates)} days in ISO week {wk[1]}, exceeding max limit of {emp.max_working_days_per_week} days.",
                suggested_resolution="Grant a weekly off on one of the days in this week and assign a backup.",
            )
            c.ai_explanation = generate_conflict_explanation(c, emp.full_name, None, None)
            conflicts.append(c)

    for emp_id, worked_set in emp_worked_dates.items():
        emp = emp_by_id.get(emp_id)
        if not emp or emp.max_working_days_per_week >= 7 or len(dates) < 7:
            continue
        for idx in range(len(dates) - 6):
            window = [dates[idx + offset] for offset in range(7)]
            worked_in_window = [wd for wd in window if wd in worked_set]
            if len(worked_in_window) > emp.max_working_days_per_week:
                end_d = worked_in_window[-1]
                if (emp_id, end_d) in flagged_emp_weeks:
                    continue
                flagged_emp_weeks.add((emp_id, end_d))
                c_type = "WEEKLY_OFF_VIOLATION" if len(worked_in_window) == 7 else "WORKING_LIMIT_VIOLATION"
                c = ConflictData(
                    date=end_d,
                    employee_id=emp_id,
                    brand_id=None,
                    process_id=None,
                    conflict_type=c_type,
                    severity="HIGH",
                    description=f"{emp.full_name} is scheduled for {len(worked_in_window)} days in the 7-day window ending {end_d}, exceeding limit of {emp.max_working_days_per_week} days.",
                    suggested_resolution="Grant a weekly off within this 7-day stretch and assign a backup.",
                )
                c.ai_explanation = generate_conflict_explanation(c, emp.full_name, None, None)
                conflicts.append(c)

    # 8. Coverage gap, insufficient staffing & overstaffing per active (brand, process)
    active_brand_ids = {b.id for b in data.brands if b.active_status}
    active_proc_ids = {p.id for p in data.processes if p.active_status}
    bp_pairs = {
        (r.brand_id, r.process_id)
        for r in data.rules
        if r.brand_id in active_brand_ids and r.process_id in active_proc_ids
    }

    for b_id, p_id in sorted(bp_pairs):
        b_name = brand_by_id[b_id].name
        p_name = proc_by_id[p_id].name
        for d in dates:
            rule = get_rule_for_date(data.rules, b_id, p_id, d)
            if not rule or not is_operating_day(rule, d, data.holiday_dates):
                continue
            assigned_staff = len(bp_day_entries.get((d, b_id, p_id), []))
            if assigned_staff < rule.min_staff_required:
                if assigned_staff == 0:
                    c_type = "COVERAGE_GAP"
                    severity = "CRITICAL"
                    desc = f"Zero staff scheduled for {b_name} ({p_name}) on {d} (requires {rule.min_staff_required})."
                else:
                    c_type = "INSUFFICIENT_STAFFING"
                    severity = "HIGH"
                    desc = f"Only {assigned_staff} of {rule.min_staff_required} required staff scheduled for {b_name} ({p_name}) on {d}."
                c = ConflictData(
                    date=d,
                    employee_id=None,
                    brand_id=b_id,
                    process_id=p_id,
                    conflict_type=c_type,
                    severity=severity,
                    description=desc,
                    suggested_resolution=f"Assign an available backup employee qualified for {b_name} ({p_name}) on {d}, or adjust minimum staffing.",
                )
                c.ai_explanation = generate_conflict_explanation(c, None, b_name, p_name)
                conflicts.append(c)
            elif rule.max_staff_required is not None and assigned_staff > rule.max_staff_required:
                c = ConflictData(
                    date=d,
                    employee_id=None,
                    brand_id=b_id,
                    process_id=p_id,
                    conflict_type="OVERSTAFFING",
                    severity="MEDIUM",
                    description=f"{assigned_staff} staff scheduled for {b_name} ({p_name}) on {d}, exceeding max limit of {rule.max_staff_required}.",
                    suggested_resolution="Reassign excess staff to understaffed processes or grant weekly off.",
                )
                c.ai_explanation = generate_conflict_explanation(c, None, b_name, p_name)
                conflicts.append(c)

    return conflicts
