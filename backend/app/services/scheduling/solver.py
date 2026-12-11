from collections import defaultdict
from datetime import date, timedelta

from app.services.scheduling.calendar import (
    build_availability_map,
    get_month_dates,
    get_rule_for_date,
    is_employee_available,
    is_operating_day,
    map_avail_to_entry_status,
    weekday_name,
)
from app.services.scheduling.types import (
    AssignmentInfo,
    EntryData,
    ScheduleInput,
    ScheduleResult,
)
from app.services.scheduling.validator import validate_roster


def generate_monthly_roster(data: ScheduleInput) -> ScheduleResult:
    """Generate a constraint-compliant monthly roster using OR-Tools CP-SAT with heuristic fallback."""
    try:
        from ortools.sat.python import cp_model  # noqa: F401
        entries, solver_used = _solve_with_cpsat(data)
    except Exception:
        entries, solver_used = _solve_with_heuristic(data)

    conflicts = validate_roster(data, entries)
    critical_or_high = [c for c in conflicts if c.severity in ("CRITICAL", "HIGH")]

    working_count = sum(1 for e in entries if e.assignment_status == "WORKING")
    off_count = sum(1 for e in entries if e.assignment_status == "WEEKLY_OFF")
    leave_count = sum(1 for e in entries if e.assignment_status == "LEAVE")
    comp_off_count = sum(1 for e in entries if e.assignment_status == "COMP_OFF")

    return ScheduleResult(
        entries=entries,
        conflicts=conflicts,
        is_valid=len(critical_or_high) == 0,
        solver_used=solver_used,
        stats={
            "total_entries": len(entries),
            "working_entries": working_count,
            "weekly_off_entries": off_count,
            "leave_entries": leave_count,
            "comp_off_entries": comp_off_count,
            "total_conflicts": len(conflicts),
            "critical_conflicts": sum(1 for c in conflicts if c.severity == "CRITICAL"),
            "high_conflicts": sum(1 for c in conflicts if c.severity == "HIGH"),
        },
    )


def _active_assignments_for_date(
    assignments: list[AssignmentInfo],
    schedulable_emp_ids: set[int],
    active_brand_ids: set[int],
    active_proc_ids: set[int],
    d: date,
) -> list[AssignmentInfo]:
    return [
        a
        for a in assignments
        if a.active_status
        and a.employee_id in schedulable_emp_ids
        and a.brand_id in active_brand_ids
        and a.process_id in active_proc_ids
        and a.start_date <= d
        and (a.end_date is None or d <= a.end_date)
    ]


def _solve_with_cpsat(data: ScheduleInput) -> tuple[list[EntryData], str]:
    from ortools.sat.python import cp_model

    model = cp_model.CpModel()
    dates = get_month_dates(data.year, data.month)
    avail_map = build_availability_map(data.availabilities)

    active_emps = [e for e in data.employees if e.employment_status == "ACTIVE"]
    schedulable_emp_ids = {e.id for e in active_emps if e.availability_status == "AVAILABLE"}
    emp_by_id = {e.id: e for e in active_emps}
    active_brand_ids = {b.id for b in data.brands if b.active_status}
    active_proc_ids = {p.id for p in data.processes if p.active_status}

    bp_pairs = {
        (r.brand_id, r.process_id)
        for r in data.rules
        if r.brand_id in active_brand_ids and r.process_id in active_proc_ids
    }

    demands: dict[tuple[date, int, int], object] = {}
    eligible_for_demand: dict[tuple[date, int, int], list[tuple[int, str]]] = defaultdict(list)

    x: dict[tuple[int, date, int, int], cp_model.IntVar] = {}
    emp_day_vars: dict[tuple[int, date], list[cp_model.IntVar]] = defaultdict(list)
    emp_week_vars: dict[tuple[int, tuple[int, int]], list[cp_model.IntVar]] = defaultdict(list)
    emp_all_vars: dict[int, list[cp_model.IntVar]] = defaultdict(list)

    for d in dates:
        day_assigns = _active_assignments_for_date(
            data.assignments, schedulable_emp_ids, active_brand_ids, active_proc_ids, d
        )
        bp_assigns: dict[tuple[int, int], list[AssignmentInfo]] = defaultdict(list)
        for a in day_assigns:
            bp_assigns[(a.brand_id, a.process_id)].append(a)

        for b_id, p_id in bp_pairs:
            rule = get_rule_for_date(data.rules, b_id, p_id, d)
            if not rule or not is_operating_day(rule, d, data.holiday_dates):
                continue
            demands[(d, b_id, p_id)] = rule
            for a in bp_assigns.get((b_id, p_id), []):
                if not is_employee_available(a.employee_id, d, avail_map):
                    continue
                if (a.employee_id, d, b_id, p_id) in x:
                    continue
                var = model.NewBoolVar(f"x_{a.employee_id}_{d.isoformat()}_{b_id}_{p_id}")
                x[(a.employee_id, d, b_id, p_id)] = var
                emp_day_vars[(a.employee_id, d)].append(var)
                iso_cal = d.isocalendar()
                emp_week_vars[(a.employee_id, (iso_cal.year, iso_cal.week))].append(var)
                emp_all_vars[a.employee_id].append(var)
                eligible_for_demand[(d, b_id, p_id)].append((a.employee_id, a.assignment_type))

    # Hard Constraint 1: One responsibility per employee per day (no double-booking / overlap)
    for (e_id, d), vars_list in emp_day_vars.items():
        if len(vars_list) > 1:
            model.Add(sum(vars_list) <= 1)

    # Hard Constraint 2a: Max working days per ISO week
    for (e_id, wk), vars_list in emp_week_vars.items():
        max_days = emp_by_id[e_id].max_working_days_per_week
        model.Add(sum(vars_list) <= max_days)

    # Hard Constraint 2b: Rolling 7-day window limit (prevents 7+ consecutive days across week boundaries)
    for e_id in schedulable_emp_ids:
        max_days = emp_by_id[e_id].max_working_days_per_week
        if max_days < 7 and len(dates) >= 7:
            for start_idx in range(len(dates) - 6):
                window_vars = []
                for offset in range(7):
                    window_vars.extend(emp_day_vars.get((e_id, dates[start_idx + offset]), []))
                if len(window_vars) > max_days:
                    model.Add(sum(window_vars) <= max_days)

    # Hard Constraint 3: Minimum & Maximum staffing per operating (d, b, p) with shortage slack
    objective_terms = []
    for (d, b_id, p_id), rule in demands.items():
        elig = eligible_for_demand.get((d, b_id, p_id), [])
        vars_list = [x[(e_id, d, b_id, p_id)] for e_id, _ in elig]
        shortage = model.NewIntVar(0, rule.min_staff_required, f"short_{d.isoformat()}_{b_id}_{p_id}")
        if vars_list:
            model.Add(sum(vars_list) + shortage >= rule.min_staff_required)
            if rule.max_staff_required is not None:
                model.Add(sum(vars_list) <= rule.max_staff_required)
        else:
            model.Add(shortage == rule.min_staff_required)
        objective_terms.append(shortage * 10000)

    # Soft Constraint 1: Respect preferred weekly off
    # Soft Constraint 2: Prefer PRIMARY over SECONDARY
    for (e_id, d, b_id, p_id), var in x.items():
        emp = emp_by_id[e_id]
        if weekday_name(d) == emp.preferred_weekly_off:
            objective_terms.append(var * 50)
        assign_type = next(
            (at for eid, at in eligible_for_demand[(d, b_id, p_id)] if eid == e_id),
            "PRIMARY",
        )
        if assign_type != "PRIMARY":
            objective_terms.append(var * 15)

    # Soft Constraint 3: Fair workload balance (minimize max_days - min_days across schedulable employees)
    if emp_all_vars:
        max_total = model.NewIntVar(0, len(dates), "max_total_days")
        min_total = model.NewIntVar(0, len(dates), "min_total_days")
        for e_id, vars_list in emp_all_vars.items():
            total_e = sum(vars_list)
            model.Add(total_e <= max_total)
            model.Add(total_e >= min_total)
        objective_terms.append((max_total - min_total) * 5)

    if objective_terms:
        model.Minimize(sum(objective_terms))

    solver = cp_model.CpSolver()
    solver.parameters.max_time_in_seconds = 10.0
    solver.parameters.num_search_workers = 4
    status = solver.Solve(model)

    if status not in (cp_model.OPTIMAL, cp_model.FEASIBLE):
        return _solve_with_heuristic(data)

    assigned_lookup: dict[tuple[int, date], tuple[int, int, object]] = {}
    for (e_id, d, b_id, p_id), var in x.items():
        if solver.Value(var) == 1:
            assigned_lookup[(e_id, d)] = (b_id, p_id, demands[(d, b_id, p_id)])

    entries = _build_entries(dates, active_emps, assigned_lookup, avail_map, data.holiday_dates)
    return entries, "OR-Tools CP-SAT"


def _solve_with_heuristic(data: ScheduleInput) -> tuple[list[EntryData], str]:
    """Deterministic constraint-based heuristic fallback."""
    dates = get_month_dates(data.year, data.month)
    avail_map = build_availability_map(data.availabilities)
    active_emps = [e for e in data.employees if e.employment_status == "ACTIVE"]
    schedulable_emp_ids = {e.id for e in active_emps if e.availability_status == "AVAILABLE"}
    emp_by_id = {e.id: e for e in active_emps}
    active_brand_ids = {b.id for b in data.brands if b.active_status}
    active_proc_ids = {p.id for p in data.processes if p.active_status}

    assigned_lookup: dict[tuple[int, date], tuple[int, int, object]] = {}
    week_counts: dict[tuple[int, tuple[int, int]], int] = defaultdict(int)
    total_counts: dict[int, int] = defaultdict(int)

    for d in dates:
        iso_cal = d.isocalendar()
        wk = (iso_cal.year, iso_cal.week)
        day_assigns = _active_assignments_for_date(
            data.assignments, schedulable_emp_ids, active_brand_ids, active_proc_ids, d
        )
        bp_assigns: dict[tuple[int, int], list[AssignmentInfo]] = defaultdict(list)
        for a in day_assigns:
            bp_assigns[(a.brand_id, a.process_id)].append(a)

        sorted_bps = sorted(bp_assigns.items(), key=lambda kv: len(kv[1]))
        for (b_id, p_id), assigns in sorted_bps:
            rule = get_rule_for_date(data.rules, b_id, p_id, d)
            if not rule or not is_operating_day(rule, d, data.holiday_dates):
                continue

            needed = rule.min_staff_required
            candidates = []
            seen_eids = set()
            for a in assigns:
                e_id = a.employee_id
                if e_id in seen_eids:
                    continue
                seen_eids.add(e_id)
                if (e_id, d) in assigned_lookup:
                    continue
                if not is_employee_available(e_id, d, avail_map):
                    continue
                max_days = emp_by_id[e_id].max_working_days_per_week
                if week_counts[(e_id, wk)] >= max_days:
                    continue
                # Rolling 7-day check
                if max_days < 7:
                    rolling_worked = sum(
                        1 for offset in range(1, 7) if (e_id, d - timedelta(days=offset)) in assigned_lookup
                    )
                    if rolling_worked >= max_days:
                        continue
                pref_penalty = 1 if weekday_name(d) == emp_by_id[e_id].preferred_weekly_off else 0
                sec_penalty = 0 if a.assignment_type == "PRIMARY" else 1
                candidates.append((pref_penalty, sec_penalty, total_counts[e_id], e_id))

            candidates.sort()
            for _, _, _, e_id in candidates[:needed]:
                assigned_lookup[(e_id, d)] = (b_id, p_id, rule)
                week_counts[(e_id, wk)] += 1
                total_counts[e_id] += 1

    entries = _build_entries(dates, active_emps, assigned_lookup, avail_map, data.holiday_dates)
    return entries, "Deterministic Heuristic"


def _build_entries(
    dates: list[date],
    active_emps: list,
    assigned_lookup: dict[tuple[int, date], tuple[int, int, object]],
    avail_map: dict,
    holiday_dates: set[date],
) -> list[EntryData]:
    entries: list[EntryData] = []
    for emp in active_emps:
        for d in dates:
            if (emp.id, d) in assigned_lookup:
                b_id, p_id, rule = assigned_lookup[(emp.id, d)]
                entries.append(
                    EntryData(
                        employee_id=emp.id,
                        date=d,
                        brand_id=b_id,
                        process_id=p_id,
                        shift_start=rule.shift_start_time,
                        shift_end=rule.shift_end_time,
                        assignment_status="WORKING",
                    )
                )
            elif (emp.id, d) in avail_map:
                avail = avail_map[(emp.id, d)]
                entries.append(
                    EntryData(
                        employee_id=emp.id,
                        date=d,
                        brand_id=None,
                        process_id=None,
                        shift_start=None,
                        shift_end=None,
                        assignment_status=map_avail_to_entry_status(avail.availability_type),
                        notes=avail.reason,
                    )
                )
            elif emp.availability_status != "AVAILABLE":
                entries.append(
                    EntryData(
                        employee_id=emp.id,
                        date=d,
                        brand_id=None,
                        process_id=None,
                        shift_start=None,
                        shift_end=None,
                        assignment_status="UNAVAILABLE",
                        notes=f"Employee status: {emp.availability_status}",
                    )
                )
            elif d in holiday_dates:
                entries.append(
                    EntryData(
                        employee_id=emp.id,
                        date=d,
                        brand_id=None,
                        process_id=None,
                        shift_start=None,
                        shift_end=None,
                        assignment_status="HOLIDAY",
                    )
                )
            else:
                entries.append(
                    EntryData(
                        employee_id=emp.id,
                        date=d,
                        brand_id=None,
                        process_id=None,
                        shift_start=None,
                        shift_end=None,
                        assignment_status="WEEKLY_OFF",
                    )
                )
    return entries
