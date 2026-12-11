import calendar
from collections import defaultdict
from datetime import date, timedelta
from typing import Optional

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import (
    Brand,
    Conflict,
    Employee,
    EmployeeAssignment,
    EmployeeAvailability,
    OperatingRule,
    Pod,
    Process,
    Roster,
    RosterEntry,
)
from app.api.roster_api import _compute_coverage

router = APIRouter()


@router.get("/dashboard")
def get_dashboard_summary(
    month: Optional[int] = Query(None, ge=1, le=12),
    year: Optional[int] = Query(None, ge=2024, le=2035),
    db: Session = Depends(get_db),
):
    today = date.today()
    target_month = month or today.month
    target_year = year or today.year

    total_employees = db.query(Employee).filter(Employee.employment_status == "ACTIVE").count()
    active_brands = db.query(Brand).filter(Brand.active_status == True).count()
    operational_pods = db.query(Pod).count()
    total_processes = db.query(Process).filter(Process.active_status == True).count()

    roster = (
        db.query(Roster)
        .filter(Roster.month == target_month, Roster.year == target_year)
        .first()
    )
    if not roster:
        roster = db.query(Roster).order_by(Roster.year.desc(), Roster.month.desc()).first()

    # Employees working today / on leave
    ref_date = today
    if roster and (roster.month != today.month or roster.year != today.year):
        ref_date = date(roster.year, roster.month, 15)

    employees_working_today = 0
    employees_on_leave = 0
    coverage_gaps = 0
    scheduling_conflicts = 0
    coverage_compliance = 100.0
    coverage_rows = []
    process_staffing = []
    weekly_availability = []

    if roster:
        entries = db.query(RosterEntry).filter(RosterEntry.roster_id == roster.id).all()
        employees_working_today = sum(
            1 for e in entries if e.date == ref_date and e.assignment_status == "WORKING"
        )
        employees_on_leave = sum(
            1
            for e in entries
            if e.date == ref_date and e.assignment_status in ("LEAVE", "COMP_OFF", "UNAVAILABLE")
        )
        open_conflicts = (
            db.query(Conflict)
            .filter(Conflict.roster_id == roster.id, Conflict.resolution_status == "OPEN")
            .all()
        )
        scheduling_conflicts = len(open_conflicts)
        coverage_gaps = sum(
            1 for c in open_conflicts if c.conflict_type in ("COVERAGE_GAP", "INSUFFICIENT_STAFFING")
        )
        coverage_rows = _compute_coverage(db, roster)
        if coverage_rows:
            total_op = sum(r["operating_days"] for r in coverage_rows)
            total_met = sum(r["fully_covered_days"] for r in coverage_rows)
            coverage_compliance = round((total_met / total_op) * 100, 1) if total_op > 0 else 100.0

        # Process-wise staffing distribution from roster entries
        proc_counts: dict[str, int] = defaultdict(int)
        for e in entries:
            if e.assignment_status == "WORKING" and e.process:
                proc_counts[e.process.name] += 1
        process_staffing = [{"name": k, "shifts": v} for k, v in proc_counts.items()]

        # Weekly workforce availability (first 7 days of roster month or around ref_date)
        num_days = calendar.monthrange(roster.year, roster.month)[1]
        start_day = min(max(1, ref_date.day - 3), max(1, num_days - 6))
        for offset in range(7):
            d = date(roster.year, roster.month, start_day + offset)
            day_entries = [e for e in entries if e.date == d]
            weekly_availability.append(
                {
                    "date": d.strftime("%b %d"),
                    "working": sum(1 for e in day_entries if e.assignment_status == "WORKING"),
                    "off": sum(1 for e in day_entries if e.assignment_status in ("WEEKLY_OFF", "HOLIDAY")),
                    "leave": sum(1 for e in day_entries if e.assignment_status in ("LEAVE", "COMP_OFF", "UNAVAILABLE")),
                }
            )
    else:
        # Count planned leaves around ref_date
        employees_on_leave = (
            db.query(EmployeeAvailability)
            .filter(
                EmployeeAvailability.date == ref_date,
                EmployeeAvailability.approval_status == "APPROVED",
                EmployeeAvailability.availability_type.in_(["PLANNED_LEAVE", "COMP_OFF", "UNAVAILABLE"]),
            )
            .count()
        )

    # Employee distribution by pod
    pods = db.query(Pod).all()
    pod_distribution = [
        {
            "name": p.name,
            "employees": db.query(Employee)
            .filter(Employee.pod_id == p.id, Employee.employment_status == "ACTIVE")
            .count(),
        }
        for p in pods
    ]

    # Employee allocation by brand
    brands = db.query(Brand).filter(Brand.active_status == True).all()
    brand_allocation = []
    for b in brands:
        emp_count = (
            db.query(EmployeeAssignment.employee_id)
            .filter(EmployeeAssignment.brand_id == b.id, EmployeeAssignment.active_status == True)
            .distinct()
            .count()
        )
        brand_allocation.append({"name": b.name, "employees": emp_count})

    # Upcoming employee leaves
    upcoming_leaves_rows = (
        db.query(EmployeeAvailability)
        .filter(
            EmployeeAvailability.date >= date(target_year, target_month, 1),
            EmployeeAvailability.availability_type.in_(["PLANNED_LEAVE", "COMP_OFF", "UNAVAILABLE"]),
        )
        .order_by(EmployeeAvailability.date.asc())
        .limit(8)
        .all()
    )
    upcoming_leaves = [
        {
            "id": r.id,
            "employee_id": r.employee_id,
            "employee_name": r.employee.full_name if r.employee else "Unknown",
            "date": r.date.isoformat(),
            "type": r.availability_type,
            "approval_status": r.approval_status,
            "reason": r.reason,
        }
        for r in upcoming_leaves_rows
    ]

    # Operational alerts
    alerts = []
    if roster:
        open_c = (
            db.query(Conflict)
            .filter(Conflict.roster_id == roster.id, Conflict.resolution_status == "OPEN")
            .order_by(Conflict.severity)
            .limit(6)
            .all()
        )
        for c in open_c:
            alerts.append(
                {
                    "type": c.conflict_type,
                    "severity": c.severity,
                    "message": c.description,
                    "date": c.date.isoformat(),
                }
            )
        if roster.status == "DRAFT":
            alerts.append(
                {
                    "type": "PENDING_APPROVAL",
                    "severity": "MEDIUM",
                    "message": f"Roster for {calendar.month_name[roster.month]} {roster.year} is still in DRAFT status.",
                    "date": date(roster.year, roster.month, 1).isoformat(),
                }
            )
    else:
        alerts.append(
            {
                "type": "NO_ROSTER",
                "severity": "HIGH",
                "message": f"No roster generated yet for {calendar.month_name[target_month]} {target_year}. Click 'Generate Roster' to build one.",
                "date": date(target_year, target_month, 1).isoformat(),
            }
        )

    pending_leaves = (
        db.query(EmployeeAvailability).filter(EmployeeAvailability.approval_status == "PENDING").count()
    )
    if pending_leaves > 0:
        alerts.append(
            {
                "type": "PENDING_LEAVE_REQUESTS",
                "severity": "MEDIUM",
                "message": f"{pending_leaves} employee leave/availability request(s) awaiting manager approval.",
                "date": today.isoformat(),
            }
        )

    return {
        "summary": {
            "total_employees": total_employees,
            "active_brands": active_brands,
            "operational_pods": operational_pods,
            "total_processes": total_processes,
            "employees_working_today": employees_working_today,
            "employees_on_leave": employees_on_leave,
            "coverage_gaps": coverage_gaps,
            "scheduling_conflicts": scheduling_conflicts,
            "coverage_compliance": coverage_compliance,
            "active_roster_id": roster.id if roster else None,
            "active_roster_status": roster.status if roster else None,
            "active_roster_month": roster.month if roster else target_month,
            "active_roster_year": roster.year if roster else target_year,
        },
        "charts": {
            "pod_distribution": pod_distribution,
            "brand_allocation": brand_allocation,
            "process_staffing": process_staffing,
            "weekly_availability": weekly_availability,
            "brand_coverage": coverage_rows,
        },
        "upcoming_leaves": upcoming_leaves,
        "alerts": alerts,
    }


@router.get("/analytics")
def get_analytics(roster_id: int, db: Session = Depends(get_db)):
    roster = db.query(Roster).filter(Roster.id == roster_id).first()
    if not roster:
        return {"error": "Roster not found"}

    entries = db.query(RosterEntry).filter(RosterEntry.roster_id == roster_id).all()
    conflicts = db.query(Conflict).filter(Conflict.roster_id == roster_id).all()
    num_days = calendar.monthrange(roster.year, roster.month)[1]

    emp_stats: dict[int, dict] = {}
    for e in entries:
        if e.employee_id not in emp_stats:
            emp_stats[e.employee_id] = {
                "employee_id": e.employee_id,
                "employee_name": e.employee.full_name if e.employee else f"Emp {e.employee_id}",
                "pod_name": e.employee.pod.name if (e.employee and e.employee.pod) else "Unassigned",
                "working_days": 0,
                "weekly_offs": 0,
                "leaves": 0,
                "comp_offs": 0,
                "holidays": 0,
            }
        st = emp_stats[e.employee_id]
        if e.assignment_status == "WORKING":
            st["working_days"] += 1
        elif e.assignment_status == "WEEKLY_OFF":
            st["weekly_offs"] += 1
        elif e.assignment_status == "LEAVE":
            st["leaves"] += 1
        elif e.assignment_status == "COMP_OFF":
            st["comp_offs"] += 1
        elif e.assignment_status == "HOLIDAY":
            st["holidays"] += 1

    for st in emp_stats.values():
        st["utilization_pct"] = round((st["working_days"] / num_days) * 100, 1)

    pod_workload: dict[str, int] = defaultdict(int)
    for st in emp_stats.values():
        pod_workload[st["pod_name"]] += st["working_days"]

    return {
        "roster_id": roster.id,
        "month": roster.month,
        "year": roster.year,
        "employee_utilization": list(emp_stats.values()),
        "brand_coverage": _compute_coverage(db, roster),
        "pod_workload": [{"name": k, "working_days": v} for k, v in pod_workload.items()],
        "conflict_summary": {
            "total": len(conflicts),
            "open": sum(1 for c in conflicts if c.resolution_status == "OPEN"),
            "resolved": sum(1 for c in conflicts if c.resolution_status == "RESOLVED"),
            "by_severity": {
                "CRITICAL": sum(1 for c in conflicts if c.severity == "CRITICAL"),
                "HIGH": sum(1 for c in conflicts if c.severity == "HIGH"),
                "MEDIUM": sum(1 for c in conflicts if c.severity == "MEDIUM"),
                "LOW": sum(1 for c in conflicts if c.severity == "LOW"),
            },
        },
    }

