from datetime import date, time

from app.services.scheduling.solver import generate_monthly_roster
from app.services.scheduling.types import (
    AssignmentInfo,
    AvailInfo,
    BrandInfo,
    EmpInfo,
    EntryData,
    ProcessInfo,
    RuleInfo,
    ScheduleInput,
)
from app.services.scheduling.validator import validate_roster


def _emp(eid, name, max_days=6, pref_off="SUNDAY"):
    return EmpInfo(eid, name, 1, "ACTIVE", max_days, pref_off, "AVAILABLE")


def _brand(bid, name, active=True):
    return BrandInfo(bid, name, active)


def _proc(pid, name, code, active=True):
    return ProcessInfo(pid, name, code, active)


# Test 1: Single-resource brand
def test_single_resource_brand_coverage():
    data = ScheduleInput(
        month=12,
        year=2026,
        employees=[_emp(1, "Priya Nair", max_days=6)],
        brands=[_brand(1, "UrbanCart")],
        processes=[_proc(1, "Customer Support", "CS")],
        assignments=[AssignmentInfo(1, 1, 1, date(2026, 1, 1), None, "PRIMARY", True)],
        rules=[RuleInfo(1, 1, "WEEKDAYS_ONLY", False, False, 1, 1, time(9, 0), time(18, 0), date(2026, 1, 1), None)],
        availabilities=[],
        holiday_dates=set(),
    )
    res = generate_monthly_roster(data)
    assert res.is_valid
    assert len(res.conflicts) == 0
    working = [e for e in res.entries if e.assignment_status == "WORKING"]
    # Weekdays in Dec 2026 = 23 days (Mon-Fri)
    assert len(working) == 23


# Test 2: Single employee unavailable -> coverage gap detected
def test_single_employee_unavailable_detects_gap():
    data = ScheduleInput(
        month=12,
        year=2026,
        employees=[_emp(1, "Priya Nair", max_days=6)],
        brands=[_brand(1, "UrbanCart")],
        processes=[_proc(1, "Customer Support", "CS")],
        assignments=[AssignmentInfo(1, 1, 1, date(2026, 1, 1), None, "PRIMARY", True)],
        rules=[RuleInfo(1, 1, "WEEKDAYS_ONLY", False, False, 1, 1, time(9, 0), time(18, 0), date(2026, 1, 1), None)],
        availabilities=[AvailInfo(1, date(2026, 12, 14), "PLANNED_LEAVE", "Personal", "APPROVED")],
        holiday_dates=set(),
    )
    res = generate_monthly_roster(data)
    assert not res.is_valid
    gaps = [c for c in res.conflicts if c.conflict_type == "COVERAGE_GAP" and c.date == date(2026, 12, 14)]
    assert len(gaps) == 1
    assert gaps[0].severity == "CRITICAL"


# Test 3: Multiple employees across different processes
def test_multiple_employees_different_processes():
    data = ScheduleInput(
        month=12,
        year=2026,
        employees=[_emp(1, "Emp A"), _emp(2, "Emp B"), _emp(3, "Emp C")],
        brands=[_brand(1, "SmartLiving")],
        processes=[_proc(1, "CS", "CS"), _proc(2, "ACC", "ACC"), _proc(3, "NDR", "NDR")],
        assignments=[
            AssignmentInfo(1, 1, 1, date(2026, 1, 1), None, "PRIMARY", True),
            AssignmentInfo(2, 1, 2, date(2026, 1, 1), None, "PRIMARY", True),
            AssignmentInfo(3, 1, 3, date(2026, 1, 1), None, "PRIMARY", True),
        ],
        rules=[
            RuleInfo(1, 1, "WEEKDAYS_ONLY", False, False, 1, 2, time(9, 0), time(18, 0), date(2026, 1, 1), None),
            RuleInfo(1, 2, "WEEKDAYS_ONLY", False, False, 1, 2, time(10, 0), time(19, 0), date(2026, 1, 1), None),
            RuleInfo(1, 3, "WEEKDAYS_ONLY", False, False, 1, 2, time(9, 0), time(18, 0), date(2026, 1, 1), None),
        ],
        availabilities=[],
        holiday_dates=set(),
    )
    res = generate_monthly_roster(data)
    assert res.is_valid
    assert len(res.conflicts) == 0


# Test 4: Shared process minimum staffing satisfied
def test_shared_process_min_staffing():
    data = ScheduleInput(
        month=12,
        year=2026,
        employees=[_emp(1, "Emp 1"), _emp(2, "Emp 2")],
        brands=[_brand(1, "FreshChoice")],
        processes=[_proc(1, "CS", "CS")],
        assignments=[
            AssignmentInfo(1, 1, 1, date(2026, 1, 1), None, "PRIMARY", True),
            AssignmentInfo(2, 1, 1, date(2026, 1, 1), None, "PRIMARY", True),
        ],
        rules=[RuleInfo(1, 1, "WEEKDAYS_ONLY", False, False, 2, 2, time(9, 0), time(18, 0), date(2026, 1, 1), None)],
        availabilities=[],
        holiday_dates=set(),
    )
    res = generate_monthly_roster(data)
    assert res.is_valid
    dec_14_work = [e for e in res.entries if e.date == date(2026, 12, 14) and e.assignment_status == "WORKING"]
    assert len(dec_14_work) == 2


# Test 5: Public holiday rules
def test_public_holiday_rules():
    holiday = date(2026, 12, 25)
    data = ScheduleInput(
        month=12,
        year=2026,
        employees=[_emp(1, "CS Emp"), _emp(2, "ACC Emp")],
        brands=[_brand(1, "UrbanCart")],
        processes=[_proc(1, "CS", "CS"), _proc(2, "ACC", "ACC")],
        assignments=[
            AssignmentInfo(1, 1, 1, date(2026, 1, 1), None, "PRIMARY", True),
            AssignmentInfo(2, 1, 2, date(2026, 1, 1), None, "PRIMARY", True),
        ],
        rules=[
            RuleInfo(1, 1, "ALL_DAYS", True, True, 1, 1, time(9, 0), time(18, 0), date(2026, 1, 1), None),
            RuleInfo(1, 2, "DAILY_EXCEPT_HOLIDAYS", True, False, 1, 1, time(10, 0), time(19, 0), date(2026, 1, 1), None),
        ],
        availabilities=[],
        holiday_dates={holiday},
    )
    res = generate_monthly_roster(data)
    cs_hol = [e for e in res.entries if e.employee_id == 1 and e.date == holiday]
    acc_hol = [e for e in res.entries if e.employee_id == 2 and e.date == holiday]
    assert cs_hol[0].assignment_status == "WORKING"
    assert acc_hol[0].assignment_status == "HOLIDAY"


# Test 6: Sunday operations (365-day process)
def test_sunday_operations_365_days():
    sunday = date(2026, 12, 6)  # Sunday
    data = ScheduleInput(
        month=12,
        year=2026,
        employees=[_emp(1, "Emp 1", max_days=6, pref_off="MONDAY"), _emp(2, "Emp 2", max_days=6, pref_off="TUESDAY")],
        brands=[_brand(1, "DailyEssentials")],
        processes=[_proc(1, "CS", "CS")],
        assignments=[
            AssignmentInfo(1, 1, 1, date(2026, 1, 1), None, "PRIMARY", True),
            AssignmentInfo(2, 1, 1, date(2026, 1, 1), None, "PRIMARY", True),
        ],
        rules=[RuleInfo(1, 1, "ALL_DAYS", True, True, 1, 2, time(9, 0), time(18, 0), date(2026, 1, 1), None)],
        availabilities=[],
        holiday_dates=set(),
    )
    res = generate_monthly_roster(data)
    assert res.is_valid
    sun_work = [e for e in res.entries if e.date == sunday and e.assignment_status == "WORKING"]
    assert len(sun_work) >= 1


# Test 7: Approved comp-off respected
def test_approved_comp_off_not_assigned():
    comp_date = date(2026, 12, 10)
    data = ScheduleInput(
        month=12,
        year=2026,
        employees=[_emp(1, "Emp 1"), _emp(2, "Emp 2")],
        brands=[_brand(1, "StyleNest")],
        processes=[_proc(1, "CS", "CS")],
        assignments=[
            AssignmentInfo(1, 1, 1, date(2026, 1, 1), None, "PRIMARY", True),
            AssignmentInfo(2, 1, 1, date(2026, 1, 1), None, "SECONDARY", True),
        ],
        rules=[RuleInfo(1, 1, "WEEKDAYS_ONLY", False, False, 1, 1, time(9, 0), time(18, 0), date(2026, 1, 1), None)],
        availabilities=[AvailInfo(1, comp_date, "COMP_OFF", "Weekend shift", "APPROVED")],
        holiday_dates=set(),
    )
    res = generate_monthly_roster(data)
    assert res.is_valid
    emp1_entry = [e for e in res.entries if e.employee_id == 1 and e.date == comp_date][0]
    emp2_entry = [e for e in res.entries if e.employee_id == 2 and e.date == comp_date][0]
    assert emp1_entry.assignment_status == "COMP_OFF"
    assert emp2_entry.assignment_status == "WORKING"


# Test 8: Double booking prevention in validator
def test_double_booking_detected():
    data = ScheduleInput(
        month=12,
        year=2026,
        employees=[_emp(1, "Emp 1")],
        brands=[_brand(1, "Brand A"), _brand(2, "Brand B")],
        processes=[_proc(1, "CS", "CS")],
        assignments=[
            AssignmentInfo(1, 1, 1, date(2026, 1, 1), None, "PRIMARY", True),
            AssignmentInfo(1, 2, 1, date(2026, 1, 1), None, "PRIMARY", True),
        ],
        rules=[],
        availabilities=[],
        holiday_dates=set(),
    )
    bad_entries = [
        EntryData(1, date(2026, 12, 7), 1, 1, time(9, 0), time(18, 0), "WORKING"),
        EntryData(1, date(2026, 12, 7), 2, 1, time(9, 0), time(18, 0), "WORKING"),
    ]
    conflicts = validate_roster(data, bad_entries)
    assert any(c.conflict_type == "DOUBLE_BOOKING" and c.severity == "CRITICAL" for c in conflicts)


# Test 9: Manual editing triggers revalidation via API
def test_manual_edit_triggers_revalidation(client):
    gen = client.post("/api/rosters/generate", json={"month": 12, "year": 2026})
    assert gen.status_code == 201
    roster = gen.json()
    roster_id = roster["id"]
    working_entry = next(e for e in roster["entries"] if e["assignment_status"] == "WORKING")
    edit_res = client.put(
        f"/api/rosters/{roster_id}/entries/{working_entry['id']}",
        json={"assignment_status": "WEEKLY_OFF", "notes": "Manual off"},
    )
    assert edit_res.status_code == 200
    body = edit_res.json()
    assert body["entry"]["is_manually_edited"] is True
    assert "conflicts" in body


# Test 10: Change impact workflow recalculates coverage & suggests backup
def test_change_impact_workflow(client):
    gen = client.post("/api/rosters/generate", json={"month": 12, "year": 2026})
    assert gen.status_code == 201
    roster = gen.json()
    roster_id = roster["id"]
    working_entry = next(e for e in roster["entries"] if e["assignment_status"] == "WORKING")

    impact = client.post(
        f"/api/rosters/{roster_id}/availability-change",
        json={
            "employee_id": working_entry["employee_id"],
            "date": working_entry["date"],
            "availability_type": "UNAVAILABLE",
            "reason": "Sudden sick leave",
            "apply_replacement": False,
        },
    )
    assert impact.status_code == 200
    data = impact.json()
    assert data["previous_schedule"]["status"] == "WORKING"
    assert "backup_suggestions" in data


# Test 11: Insufficient resources reported explicitly
def test_insufficient_resources_reported():
    data = ScheduleInput(
        month=12,
        year=2026,
        employees=[_emp(1, "Only One")],
        brands=[_brand(1, "BigBrand")],
        processes=[_proc(1, "CS", "CS")],
        assignments=[AssignmentInfo(1, 1, 1, date(2026, 1, 1), None, "PRIMARY", True)],
        rules=[RuleInfo(1, 1, "WEEKDAYS_ONLY", False, False, 2, 3, time(9, 0), time(18, 0), date(2026, 1, 1), None)],
        availabilities=[],
        holiday_dates=set(),
    )
    res = generate_monthly_roster(data)
    assert not res.is_valid
    assert any(c.conflict_type == "INSUFFICIENT_STAFFING" for c in res.conflicts)


# Test 12: Historical preservation when employee is deactivated
def test_historical_preservation_on_deactivation(client):
    gen = client.post("/api/rosters/generate", json={"month": 12, "year": 2026})
    assert gen.status_code == 201
    roster_id = gen.json()["id"]
    emp_id = gen.json()["entries"][0]["employee_id"]

    del_res = client.delete(f"/api/employees/{emp_id}")
    assert del_res.status_code == 200

    roster_after = client.get(f"/api/rosters/{roster_id}")
    assert roster_after.status_code == 200
    assert any(e["employee_id"] == emp_id for e in roster_after.json()["entries"])



# Test 13: Operating rule with zero assigned employees reports COVERAGE_GAP
def test_zero_assigned_employees_reports_coverage_gap():
    data = ScheduleInput(
        month=12,
        year=2026,
        employees=[_emp(1, "Unassigned Emp")],
        brands=[_brand(1, "OrphanBrand")],
        processes=[_proc(1, "CS", "CS")],
        assignments=[],
        rules=[RuleInfo(1, 1, "WEEKDAYS_ONLY", False, False, 1, 1, time(9, 0), time(18, 0), date(2026, 1, 1), None)],
        availabilities=[],
        holiday_dates=set(),
    )
    res = generate_monthly_roster(data)
    assert not res.is_valid
    assert any(c.conflict_type == "COVERAGE_GAP" and c.severity == "CRITICAL" for c in res.conflicts)


# Test 14: Global employee availability_status != AVAILABLE is respected by solver & validator
def test_global_unavailable_employee_not_scheduled():
    unavail_emp = EmpInfo(1, "On Sabbatical", 1, "ACTIVE", 6, "SUNDAY", "UNAVAILABLE")
    data = ScheduleInput(
        month=12,
        year=2026,
        employees=[unavail_emp],
        brands=[_brand(1, "UrbanCart")],
        processes=[_proc(1, "CS", "CS")],
        assignments=[AssignmentInfo(1, 1, 1, date(2026, 1, 1), None, "PRIMARY", True)],
        rules=[RuleInfo(1, 1, "WEEKDAYS_ONLY", False, False, 1, 1, time(9, 0), time(18, 0), date(2026, 1, 1), None)],
        availabilities=[],
        holiday_dates=set(),
    )
    res = generate_monthly_roster(data)
    assert not res.is_valid
    assert all(e.assignment_status == "UNAVAILABLE" for e in res.entries)
    # Validator must also catch manual override
    bad_entries = [EntryData(1, date(2026, 12, 7), 1, 1, time(9, 0), time(18, 0), "WORKING")]
    conflicts = validate_roster(data, bad_entries)
    assert any(c.conflict_type == "UNAVAILABLE_ASSIGNMENT" and c.severity == "CRITICAL" for c in conflicts)


# Test 15: Rolling 7-day window prevents 7 consecutive working days across ISO week boundary
def test_rolling_seven_day_limit_enforced():
    # Dec 2026: Dec 1 is Tuesday. Wed Dec 2..Tue Dec 8 spans ISO week 49 and 50.
    data = ScheduleInput(
        month=12,
        year=2026,
        employees=[_emp(1, "Solo 365", max_days=6, pref_off="SUNDAY")],
        brands=[_brand(1, "AlwaysOn")],
        processes=[_proc(1, "CS", "CS")],
        assignments=[AssignmentInfo(1, 1, 1, date(2026, 1, 1), None, "PRIMARY", True)],
        rules=[RuleInfo(1, 1, "ALL_DAYS", True, True, 1, 1, time(9, 0), time(18, 0), date(2026, 1, 1), None)],
        availabilities=[],
        holiday_dates=set(),
    )
    res = generate_monthly_roster(data)
    worked = sorted(e.date for e in res.entries if e.assignment_status == "WORKING")
    worked_set = set(worked)
    # Verify no 7 consecutive days worked
    for d_idx in range(1, 26):
        window = [date(2026, 12, d_idx + offset) for offset in range(7)]
        assert sum(1 for d in window if d in worked_set) <= 6
    # Verify validator catches 7 consecutive days across week boundary (Dec 2..Dec 8)
    bad_entries = [
        EntryData(1, date(2026, 12, day), 1, 1, time(9, 0), time(18, 0), "WORKING")
        for day in range(2, 9)
    ]
    conflicts = validate_roster(data, bad_entries)
    assert any(c.conflict_type == "WEEKLY_OFF_VIOLATION" and c.severity == "HIGH" for c in conflicts)


# Test 16: Assignment effective date window enforced by both solver and validator
def test_assignment_effective_date_window():
    data = ScheduleInput(
        month=12,
        year=2026,
        employees=[_emp(1, "Temp Emp")],
        brands=[_brand(1, "UrbanCart")],
        processes=[_proc(1, "CS", "CS")],
        assignments=[AssignmentInfo(1, 1, 1, date(2026, 12, 15), date(2026, 12, 20), "PRIMARY", True)],
        rules=[RuleInfo(1, 1, "WEEKDAYS_ONLY", False, False, 1, 1, time(9, 0), time(18, 0), date(2026, 1, 1), None)],
        availabilities=[],
        holiday_dates=set(),
    )
    res = generate_monthly_roster(data)
    worked_dates = {e.date for e in res.entries if e.assignment_status == "WORKING"}
    assert all(date(2026, 12, 15) <= d <= date(2026, 12, 20) for d in worked_dates)
    # Manual entry outside effective window must be flagged by validator
    bad_entries = [EntryData(1, date(2026, 12, 10), 1, 1, time(9, 0), time(18, 0), "WORKING")]
    conflicts = validate_roster(data, bad_entries)
    assert any(c.conflict_type == "UNAVAILABLE_ASSIGNMENT" and c.severity == "HIGH" for c in conflicts)


# Test 17: Closed day scheduling flagged as HIGH and invalidates roster
def test_closed_day_scheduling_flagged_high():
    sunday = date(2026, 12, 6)
    data = ScheduleInput(
        month=12,
        year=2026,
        employees=[_emp(1, "Emp 1")],
        brands=[_brand(1, "WeekdayBrand")],
        processes=[_proc(1, "NDR", "NDR")],
        assignments=[AssignmentInfo(1, 1, 1, date(2026, 1, 1), None, "PRIMARY", True)],
        rules=[RuleInfo(1, 1, "WEEKDAYS_ONLY", False, False, 1, 1, time(9, 0), time(18, 0), date(2026, 1, 1), None)],
        availabilities=[],
        holiday_dates=set(),
    )
    bad_entries = [EntryData(1, sunday, 1, 1, time(9, 0), time(18, 0), "WORKING")]
    conflicts = validate_roster(data, bad_entries)
    closed = [c for c in conflicts if c.conflict_type == "CLOSED_DAY_SCHEDULED"]
    assert len(closed) == 1
    assert closed[0].severity == "HIGH"


# Test 18: Heuristic fallback solver produces valid roster
def test_heuristic_fallback_valid():
    from app.services.scheduling.solver import _solve_with_heuristic

    data = ScheduleInput(
        month=12,
        year=2026,
        employees=[_emp(1, "Emp 1"), _emp(2, "Emp 2")],
        brands=[_brand(1, "StyleNest")],
        processes=[_proc(1, "CS", "CS")],
        assignments=[
            AssignmentInfo(1, 1, 1, date(2026, 1, 1), None, "PRIMARY", True),
            AssignmentInfo(2, 1, 1, date(2026, 1, 1), None, "SECONDARY", True),
        ],
        rules=[RuleInfo(1, 1, "ALL_DAYS", True, True, 1, 1, time(9, 0), time(18, 0), date(2026, 1, 1), None)],
        availabilities=[],
        holiday_dates=set(),
    )
    entries, solver_used = _solve_with_heuristic(data)
    assert solver_used == "Deterministic Heuristic"
    conflicts = validate_roster(data, entries)
    assert len(conflicts) == 0


# Test 19: Soft constraints prefer PRIMARY and respect preferred weekly off
def test_soft_constraints_primary_and_preferred_off():
    data = ScheduleInput(
        month=12,
        year=2026,
        employees=[_emp(1, "Primary Emp", pref_off="WEDNESDAY"), _emp(2, "Backup Emp", pref_off="THURSDAY")],
        brands=[_brand(1, "BrandOne")],
        processes=[_proc(1, "CS", "CS")],
        assignments=[
            AssignmentInfo(1, 1, 1, date(2026, 1, 1), None, "PRIMARY", True),
            AssignmentInfo(2, 1, 1, date(2026, 1, 1), None, "SECONDARY", True),
        ],
        rules=[RuleInfo(1, 1, "ALL_DAYS", True, True, 1, 1, time(9, 0), time(18, 0), date(2026, 1, 1), None)],
        availabilities=[],
        holiday_dates=set(),
    )
    res = generate_monthly_roster(data)
    assert res.is_valid
    # On Wednesdays (e.g. Dec 2), Primary Emp should get preferred off and Backup Emp should cover
    dec2_primary = [e for e in res.entries if e.employee_id == 1 and e.date == date(2026, 12, 2)][0]
    dec2_backup = [e for e in res.entries if e.employee_id == 2 and e.date == date(2026, 12, 2)][0]
    assert dec2_primary.assignment_status == "WEEKLY_OFF"
    assert dec2_backup.assignment_status == "WORKING"


# Test 20: Overstaffing detected by validator
def test_overstaffing_detected():
    data = ScheduleInput(
        month=12,
        year=2026,
        employees=[_emp(1, "Emp 1"), _emp(2, "Emp 2")],
        brands=[_brand(1, "CappedBrand")],
        processes=[_proc(1, "CS", "CS")],
        assignments=[
            AssignmentInfo(1, 1, 1, date(2026, 1, 1), None, "PRIMARY", True),
            AssignmentInfo(2, 1, 1, date(2026, 1, 1), None, "PRIMARY", True),
        ],
        rules=[RuleInfo(1, 1, "WEEKDAYS_ONLY", False, False, 1, 1, time(9, 0), time(18, 0), date(2026, 1, 1), None)],
        availabilities=[],
        holiday_dates=set(),
    )
    bad_entries = [
        EntryData(1, date(2026, 12, 7), 1, 1, time(9, 0), time(18, 0), "WORKING"),
        EntryData(2, date(2026, 12, 7), 1, 1, time(9, 0), time(18, 0), "WORKING"),
    ]
    conflicts = validate_roster(data, bad_entries)
    assert any(c.conflict_type == "OVERSTAFFING" for c in conflicts)
