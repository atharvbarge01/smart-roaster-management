import calendar
from datetime import date, datetime
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import (
    Brand,
    Conflict,
    Employee,
    EmployeeAssignment,
    EmployeeAvailability,
    OperatingRule,
    Process,
    PublicHoliday,
    Roster,
    RosterEntry,
)
from app.schemas import (
    AvailabilityChangeRequest,
    ConflictOut,
    ConflictResolveRequest,
    RosterDetailOut,
    RosterEntryOut,
    RosterEntryUpdate,
    RosterGenerateRequest,
    RosterOut,
)
from app.services.scheduling.calendar import get_month_dates, is_operating_day
from app.services.scheduling.change_impact import find_backup_candidates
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

router = APIRouter()


def build_schedule_input(db: Session, month: int, year: int) -> ScheduleInput:
    num_days = calendar.monthrange(year, month)[1]
    start_d = date(year, month, 1)
    end_d = date(year, month, num_days)

    employees = [
        EmpInfo(
            id=e.id,
            full_name=e.full_name,
            pod_id=e.pod_id,
            employment_status=e.employment_status,
            max_working_days_per_week=e.max_working_days_per_week,
            preferred_weekly_off=e.preferred_weekly_off,
            availability_status=e.availability_status,
        )
        for e in db.query(Employee).all()
    ]
    brands = [BrandInfo(id=b.id, name=b.name, active_status=b.active_status) for b in db.query(Brand).all()]
    processes = [
        ProcessInfo(id=p.id, name=p.name, code=p.code, active_status=p.active_status)
        for p in db.query(Process).all()
    ]
    assignments = [
        AssignmentInfo(
            employee_id=a.employee_id,
            brand_id=a.brand_id,
            process_id=a.process_id,
            start_date=a.start_date,
            end_date=a.end_date,
            assignment_type=a.assignment_type,
            active_status=a.active_status,
        )
        for a in db.query(EmployeeAssignment).all()
    ]
    rules = [
        RuleInfo(
            brand_id=r.brand_id,
            process_id=r.process_id,
            operating_type=r.operating_type,
            sunday_working=r.sunday_working,
            public_holiday_working=r.public_holiday_working,
            min_staff_required=r.min_staff_required,
            max_staff_required=r.max_staff_required,
            shift_start_time=r.shift_start_time,
            shift_end_time=r.shift_end_time,
            effective_from=r.effective_from,
            effective_until=r.effective_until,
        )
        for r in db.query(OperatingRule).all()
    ]
    avails = [
        AvailInfo(
            employee_id=av.employee_id,
            date=av.date,
            availability_type=av.availability_type,
            reason=av.reason,
            approval_status=av.approval_status,
        )
        for av in db.query(EmployeeAvailability)
        .filter(EmployeeAvailability.date >= start_d, EmployeeAvailability.date <= end_d)
        .all()
    ]
    holidays = {
        h.holiday_date
        for h in db.query(PublicHoliday)
        .filter(PublicHoliday.holiday_date >= start_d, PublicHoliday.holiday_date <= end_d)
        .all()
    }
    return ScheduleInput(
        month=month,
        year=year,
        employees=employees,
        brands=brands,
        processes=processes,
        assignments=assignments,
        rules=rules,
        availabilities=avails,
        holiday_dates=holidays,
    )


def _entry_to_out(e: RosterEntry) -> RosterEntryOut:
    return RosterEntryOut(
        id=e.id,
        roster_id=e.roster_id,
        employee_id=e.employee_id,
        employee_name=e.employee.full_name if e.employee else None,
        pod_id=e.employee.pod_id if e.employee else None,
        pod_name=e.employee.pod.name if (e.employee and e.employee.pod) else None,
        date=e.date,
        brand_id=e.brand_id,
        brand_name=e.brand.name if e.brand else None,
        process_id=e.process_id,
        process_name=e.process.name if e.process else None,
        process_code=e.process.code if e.process else None,
        shift_start=e.shift_start,
        shift_end=e.shift_end,
        assignment_status=e.assignment_status,
        is_manually_edited=e.is_manually_edited,
        notes=e.notes,
    )


def _conflict_to_out(c: Conflict) -> ConflictOut:
    return ConflictOut(
        id=c.id,
        roster_id=c.roster_id,
        date=c.date,
        employee_id=c.employee_id,
        employee_name=c.employee.full_name if c.employee else None,
        brand_id=c.brand_id,
        brand_name=c.brand.name if c.brand else None,
        process_id=c.process_id,
        process_name=c.process.name if c.process else None,
        conflict_type=c.conflict_type,
        severity=c.severity,
        description=c.description,
        suggested_resolution=c.suggested_resolution,
        ai_explanation=c.ai_explanation,
        resolution_status=c.resolution_status,
    )


def _sync_roster_validation(db: Session, roster: Roster) -> list[Conflict]:
    """Re-run independent validation on current DB entries and refresh Conflict rows."""
    sched_input = build_schedule_input(db, roster.month, roster.year)
    db_entries = db.query(RosterEntry).filter(RosterEntry.roster_id == roster.id).all()
    entry_data = [
        EntryData(
            employee_id=e.employee_id,
            date=e.date,
            brand_id=e.brand_id,
            process_id=e.process_id,
            shift_start=e.shift_start,
            shift_end=e.shift_end,
            assignment_status=e.assignment_status,
            is_manually_edited=e.is_manually_edited,
            notes=e.notes,
        )
        for e in db_entries
    ]
    new_conflicts = validate_roster(sched_input, entry_data)
    db.query(Conflict).filter(Conflict.roster_id == roster.id).delete()
    saved_conflicts = []
    for c in new_conflicts:
        row = Conflict(
            roster_id=roster.id,
            date=c.date,
            employee_id=c.employee_id,
            brand_id=c.brand_id,
            process_id=c.process_id,
            conflict_type=c.conflict_type,
            severity=c.severity,
            description=c.description,
            suggested_resolution=c.suggested_resolution,
            ai_explanation=c.ai_explanation,
            resolution_status="OPEN",
        )
        db.add(row)
        saved_conflicts.append(row)

    critical_or_high = [c for c in new_conflicts if c.severity in ("CRITICAL", "HIGH")]
    if len(critical_or_high) == 0 and roster.status == "DRAFT":
        roster.status = "VALIDATED"
    elif len(critical_or_high) > 0 and roster.status in ("VALIDATED", "APPROVED", "PUBLISHED"):
        roster.status = "DRAFT"
    roster.last_updated_at = datetime.utcnow()
    db.commit()
    return db.query(Conflict).filter(Conflict.roster_id == roster.id).all()


@router.post("/rosters/generate", response_model=RosterDetailOut, status_code=status.HTTP_201_CREATED)
def generate_roster(payload: RosterGenerateRequest, db: Session = Depends(get_db)):
    existing = db.query(Roster).filter(Roster.month == payload.month, Roster.year == payload.year).first()
    if existing:
        if not payload.overwrite_existing:
            raise HTTPException(status_code=400, detail="Roster for this month and year already exists.")
        db.delete(existing)
        db.commit()

    sched_input = build_schedule_input(db, payload.month, payload.year)
    result = generate_monthly_roster(sched_input)

    roster = Roster(
        month=payload.month,
        year=payload.year,
        status="DRAFT",
        created_by=payload.created_by,
        summary_notes=f"Generated via {result.solver_used}. Working entries: {result.stats.get('working_entries', 0)}, Conflicts: {len(result.conflicts)}.",
    )
    db.add(roster)
    db.flush()

    for ed in result.entries:
        db.add(
            RosterEntry(
                roster_id=roster.id,
                employee_id=ed.employee_id,
                date=ed.date,
                brand_id=ed.brand_id,
                process_id=ed.process_id,
                shift_start=ed.shift_start,
                shift_end=ed.shift_end,
                assignment_status=ed.assignment_status,
                is_manually_edited=ed.is_manually_edited,
                notes=ed.notes,
            )
        )

    for c in result.conflicts:
        db.add(
            Conflict(
                roster_id=roster.id,
                date=c.date,
                employee_id=c.employee_id,
                brand_id=c.brand_id,
                process_id=c.process_id,
                conflict_type=c.conflict_type,
                severity=c.severity,
                description=c.description,
                suggested_resolution=c.suggested_resolution,
                ai_explanation=c.ai_explanation,
                resolution_status="OPEN",
            )
        )

    db.commit()
    return get_roster_detail(roster.id, db)


@router.get("/rosters", response_model=list[RosterOut])
def list_rosters(db: Session = Depends(get_db)):
    rosters = db.query(Roster).order_by(Roster.year.desc(), Roster.month.desc()).all()
    out = []
    for r in rosters:
        total_entries = db.query(RosterEntry).filter(RosterEntry.roster_id == r.id).count()
        open_conflicts = db.query(Conflict).filter(Conflict.roster_id == r.id, Conflict.resolution_status == "OPEN").count()
        out.append(
            RosterOut(
                id=r.id,
                month=r.month,
                year=r.year,
                status=r.status,
                generated_at=r.generated_at,
                last_updated_at=r.last_updated_at,
                created_by=r.created_by,
                summary_notes=r.summary_notes,
                total_entries=total_entries,
                open_conflicts=open_conflicts,
            )
        )
    return out


@router.get("/rosters/{roster_id}", response_model=RosterDetailOut)
def get_roster_detail(roster_id: int, db: Session = Depends(get_db)):
    r = db.query(Roster).filter(Roster.id == roster_id).first()
    if not r:
        raise HTTPException(status_code=404, detail="Roster not found.")
    entries = db.query(RosterEntry).filter(RosterEntry.roster_id == r.id).order_by(RosterEntry.date, RosterEntry.employee_id).all()
    conflicts = db.query(Conflict).filter(Conflict.roster_id == r.id).order_by(Conflict.date, Conflict.severity).all()
    open_conflicts = sum(1 for c in conflicts if c.resolution_status == "OPEN")
    return RosterDetailOut(
        id=r.id,
        month=r.month,
        year=r.year,
        status=r.status,
        generated_at=r.generated_at,
        last_updated_at=r.last_updated_at,
        created_by=r.created_by,
        summary_notes=r.summary_notes,
        total_entries=len(entries),
        open_conflicts=open_conflicts,
        entries=[_entry_to_out(e) for e in entries],
        conflicts=[_conflict_to_out(c) for c in conflicts],
        stats={
            "working": sum(1 for e in entries if e.assignment_status == "WORKING"),
            "weekly_off": sum(1 for e in entries if e.assignment_status == "WEEKLY_OFF"),
            "leave": sum(1 for e in entries if e.assignment_status == "LEAVE"),
            "comp_off": sum(1 for e in entries if e.assignment_status == "COMP_OFF"),
            "holiday": sum(1 for e in entries if e.assignment_status == "HOLIDAY"),
            "unavailable": sum(1 for e in entries if e.assignment_status == "UNAVAILABLE"),
        },
    )


@router.put("/rosters/{roster_id}/entries/{entry_id}")
def update_roster_entry(roster_id: int, entry_id: int, payload: RosterEntryUpdate, db: Session = Depends(get_db)):
    roster = db.query(Roster).filter(Roster.id == roster_id).first()
    if not roster:
        raise HTTPException(status_code=404, detail="Roster not found.")
    entry = db.query(RosterEntry).filter(RosterEntry.id == entry_id, RosterEntry.roster_id == roster_id).first()
    if not entry:
        raise HTTPException(status_code=404, detail="Roster entry not found.")

    data = payload.model_dump(exclude_unset=True, exclude={"allow_override"})
    # Enforce hard constraint unless explicit override is passed
    if data.get("assignment_status") == "WORKING" and not payload.allow_override:
        avail = (
            db.query(EmployeeAvailability)
            .filter(
                EmployeeAvailability.employee_id == entry.employee_id,
                EmployeeAvailability.date == entry.date,
                EmployeeAvailability.approval_status == "APPROVED",
                EmployeeAvailability.availability_type.in_(["PLANNED_LEAVE", "COMP_OFF", "UNAVAILABLE"]),
            )
            .first()
        )
        if avail:
            raise HTTPException(
                status_code=400,
                detail=f"Cannot schedule employee on {entry.date}: employee has approved {avail.availability_type}.",
            )

    for k, v in data.items():
        setattr(entry, k, v)
    if data.get("assignment_status") and data["assignment_status"] != "WORKING":
        entry.brand_id = None
        entry.process_id = None
        entry.shift_start = None
        entry.shift_end = None
    entry.is_manually_edited = True
    db.commit()

    conflicts = _sync_roster_validation(db, roster)
    db.refresh(entry)
    return {
        "entry": _entry_to_out(entry),
        "conflicts": [_conflict_to_out(c) for c in conflicts],
        "roster_status": roster.status,
    }


@router.post("/rosters/{roster_id}/validate")
def validate_roster_endpoint(roster_id: int, db: Session = Depends(get_db)):
    roster = db.query(Roster).filter(Roster.id == roster_id).first()
    if not roster:
        raise HTTPException(status_code=404, detail="Roster not found.")
    conflicts = _sync_roster_validation(db, roster)
    critical_or_high = [c for c in conflicts if c.severity in ("CRITICAL", "HIGH") and c.resolution_status == "OPEN"]
    return {
        "roster_id": roster.id,
        "status": roster.status,
        "is_valid": len(critical_or_high) == 0,
        "total_conflicts": len(conflicts),
        "conflicts": [_conflict_to_out(c) for c in conflicts],
    }


@router.post("/rosters/{roster_id}/publish")
def publish_roster(roster_id: int, db: Session = Depends(get_db)):
    roster = db.query(Roster).filter(Roster.id == roster_id).first()
    if not roster:
        raise HTTPException(status_code=404, detail="Roster not found.")
    conflicts = _sync_roster_validation(db, roster)
    critical = [c for c in conflicts if c.severity == "CRITICAL" and c.resolution_status == "OPEN"]
    if critical:
        raise HTTPException(
            status_code=400,
            detail=f"Cannot publish roster with {len(critical)} unresolved CRITICAL conflicts.",
        )
    roster.status = "PUBLISHED"
    roster.last_updated_at = datetime.utcnow()
    db.commit()
    return {"roster_id": roster.id, "status": roster.status, "message": "Roster published successfully."}


# ===================== CONFLICTS =====================
@router.get("/conflicts", response_model=list[ConflictOut])
def list_conflicts(
    roster_id: Optional[int] = None,
    severity: Optional[str] = None,
    brand_id: Optional[int] = None,
    process_id: Optional[int] = None,
    employee_id: Optional[int] = None,
    resolution_status: Optional[str] = None,
    db: Session = Depends(get_db),
):
    q = db.query(Conflict)
    if roster_id is not None:
        q = q.filter(Conflict.roster_id == roster_id)
    if severity:
        q = q.filter(Conflict.severity == severity)
    if brand_id is not None:
        q = q.filter(Conflict.brand_id == brand_id)
    if process_id is not None:
        q = q.filter(Conflict.process_id == process_id)
    if employee_id is not None:
        q = q.filter(Conflict.employee_id == employee_id)
    if resolution_status:
        q = q.filter(Conflict.resolution_status == resolution_status)
    return [_conflict_to_out(c) for c in q.order_by(Conflict.date, Conflict.severity).all()]


@router.post("/conflicts/{conflict_id}/resolve")
def resolve_conflict(conflict_id: int, payload: ConflictResolveRequest, db: Session = Depends(get_db)):
    conflict = db.query(Conflict).filter(Conflict.id == conflict_id).first()
    if not conflict:
        raise HTTPException(status_code=404, detail="Conflict not found.")
    roster = db.query(Roster).filter(Roster.id == conflict.roster_id).first()

    if payload.resolution_action == "REASSIGN_EMPLOYEE" and payload.replacement_employee_id:
        if not conflict.brand_id or not conflict.process_id:
            raise HTTPException(status_code=400, detail="Conflict has no brand/process to reassign.")
        rule = (
            db.query(OperatingRule)
            .filter(OperatingRule.brand_id == conflict.brand_id, OperatingRule.process_id == conflict.process_id)
            .first()
        )
        entry = (
            db.query(RosterEntry)
            .filter(
                RosterEntry.roster_id == conflict.roster_id,
                RosterEntry.employee_id == payload.replacement_employee_id,
                RosterEntry.date == conflict.date,
            )
            .first()
        )
        if not entry:
            entry = RosterEntry(
                roster_id=conflict.roster_id,
                employee_id=payload.replacement_employee_id,
                date=conflict.date,
                assignment_status="WORKING",
            )
            db.add(entry)
        entry.brand_id = conflict.brand_id
        entry.process_id = conflict.process_id
        entry.shift_start = rule.shift_start_time if rule else None
        entry.shift_end = rule.shift_end_time if rule else None
        entry.assignment_status = "WORKING"
        entry.is_manually_edited = True
        entry.notes = payload.notes or f"Assigned to resolve conflict #{conflict.id}"
        db.commit()
        updated_conflicts = _sync_roster_validation(db, roster)
        return {
            "message": "Replacement assigned and roster revalidated.",
            "remaining_conflicts": len(updated_conflicts),
            "conflicts": [_conflict_to_out(c) for c in updated_conflicts],
        }

    # Verify underlying issue is actually fixed before marking resolved
    updated_conflicts = _sync_roster_validation(db, roster)
    still_exists = any(
        c.date == conflict.date
        and c.conflict_type == conflict.conflict_type
        and c.brand_id == conflict.brand_id
        and c.process_id == conflict.process_id
        and c.employee_id == conflict.employee_id
        for c in updated_conflicts
    )
    if still_exists:
        raise HTTPException(
            status_code=400,
            detail="Underlying scheduling issue still exists. Fix the schedule entry or assign a backup first.",
        )
    return {"message": "Conflict resolved and verified.", "remaining_conflicts": len(updated_conflicts)}


# ===================== COVERAGE =====================
@router.get("/coverage")
def get_coverage(roster_id: int, db: Session = Depends(get_db)):
    roster = db.query(Roster).filter(Roster.id == roster_id).first()
    if not roster:
        raise HTTPException(status_code=404, detail="Roster not found.")
    return _compute_coverage(db, roster)


@router.get("/coverage/{brand_id}")
def get_brand_coverage(brand_id: int, roster_id: int, db: Session = Depends(get_db)):
    roster = db.query(Roster).filter(Roster.id == roster_id).first()
    if not roster:
        raise HTTPException(status_code=404, detail="Roster not found.")
    return _compute_coverage(db, roster, brand_id=brand_id)


def _compute_coverage(db: Session, roster: Roster, brand_id: Optional[int] = None) -> list[dict]:
    sched_input = build_schedule_input(db, roster.month, roster.year)
    dates = get_month_dates(roster.year, roster.month)
    brand_map = {b.id: b.name for b in sched_input.brands if b.active_status}
    proc_map = {p.id: p.name for p in sched_input.processes if p.active_status}

    working_entries = (
        db.query(RosterEntry)
        .filter(RosterEntry.roster_id == roster.id, RosterEntry.assignment_status == "WORKING")
        .all()
    )
    counts: dict[tuple[date, int, int], int] = {}
    for e in working_entries:
        if e.brand_id and e.process_id:
            k = (e.date, e.brand_id, e.process_id)
            counts[k] = counts.get(k, 0) + 1

    rows = []
    for r in sched_input.rules:
        if brand_id is not None and r.brand_id != brand_id:
            continue
        if r.brand_id not in brand_map or r.process_id not in proc_map:
            continue
        op_days = 0
        met_days = 0
        gap_days = 0
        for d in dates:
            if not is_operating_day(r, d, sched_input.holiday_dates):
                continue
            op_days += 1
            c = counts.get((d, r.brand_id, r.process_id), 0)
            if c >= r.min_staff_required:
                met_days += 1
            else:
                gap_days += 1
        pct = round((met_days / op_days) * 100, 1) if op_days > 0 else 100.0
        rows.append(
            {
                "brand_id": r.brand_id,
                "brand_name": brand_map[r.brand_id],
                "process_id": r.process_id,
                "process_name": proc_map[r.process_id],
                "operating_type": r.operating_type,
                "min_staff_required": r.min_staff_required,
                "operating_days": op_days,
                "fully_covered_days": met_days,
                "gap_days": gap_days,
                "coverage_percentage": pct,
            }
        )
    return rows


# ===================== CHANGE MANAGEMENT & IMPACT ANALYSIS =====================
@router.post("/rosters/{roster_id}/availability-change")
def handle_availability_change(roster_id: int, payload: AvailabilityChangeRequest, db: Session = Depends(get_db)):
    """Mandatory change-management workflow: mark employee unavailable, preserve unaffected entries, recalculate coverage, suggest/apply backup."""
    roster = db.query(Roster).filter(Roster.id == roster_id).first()
    if not roster:
        raise HTTPException(status_code=404, detail="Roster not found.")
    emp = db.query(Employee).filter(Employee.id == payload.employee_id).first()
    if not emp:
        raise HTTPException(status_code=404, detail="Employee not found.")

    # 1. Record availability change
    avail = EmployeeAvailability(
        employee_id=payload.employee_id,
        date=payload.date,
        availability_type=payload.availability_type,
        reason=payload.reason,
        approval_status="APPROVED",
    )
    db.add(avail)

    # 2. Identify affected entry
    affected_entry = (
        db.query(RosterEntry)
        .filter(
            RosterEntry.roster_id == roster_id,
            RosterEntry.employee_id == payload.employee_id,
            RosterEntry.date == payload.date,
        )
        .first()
    )
    previous_schedule = None
    affected_brand_id = None
    affected_process_id = None

    if affected_entry:
        previous_schedule = {
            "employee_id": affected_entry.employee_id,
            "employee_name": emp.full_name,
            "brand_id": affected_entry.brand_id,
            "brand_name": affected_entry.brand.name if affected_entry.brand else None,
            "process_id": affected_entry.process_id,
            "process_name": affected_entry.process.name if affected_entry.process else None,
            "status": affected_entry.assignment_status,
        }
        affected_brand_id = affected_entry.brand_id
        affected_process_id = affected_entry.process_id
        affected_entry.assignment_status = (
            "LEAVE" if payload.availability_type == "PLANNED_LEAVE"
            else "COMP_OFF" if payload.availability_type == "COMP_OFF"
            else "UNAVAILABLE"
        )
        affected_entry.brand_id = None
        affected_entry.process_id = None
        affected_entry.shift_start = None
        affected_entry.shift_end = None
        affected_entry.is_manually_edited = True
        affected_entry.notes = payload.reason

    db.commit()

    # 3. Apply replacement if manager approved one
    new_schedule = None
    if payload.apply_replacement and payload.replacement_employee_id and affected_brand_id and affected_process_id:
        rule = (
            db.query(OperatingRule)
            .filter(OperatingRule.brand_id == affected_brand_id, OperatingRule.process_id == affected_process_id)
            .first()
        )
        rep_entry = (
            db.query(RosterEntry)
            .filter(
                RosterEntry.roster_id == roster_id,
                RosterEntry.employee_id == payload.replacement_employee_id,
                RosterEntry.date == payload.date,
            )
            .first()
        )
        rep_emp = db.query(Employee).filter(Employee.id == payload.replacement_employee_id).first()
        if rep_entry:
            rep_entry.brand_id = affected_brand_id
            rep_entry.process_id = affected_process_id
            rep_entry.shift_start = rule.shift_start_time if rule else None
            rep_entry.shift_end = rule.shift_end_time if rule else None
            rep_entry.assignment_status = "WORKING"
            rep_entry.is_manually_edited = True
            rep_entry.notes = f"Backup replacement for {emp.full_name}"
        else:
            db.add(
                RosterEntry(
                    roster_id=roster_id,
                    employee_id=payload.replacement_employee_id,
                    date=payload.date,
                    brand_id=affected_brand_id,
                    process_id=affected_process_id,
                    shift_start=rule.shift_start_time if rule else None,
                    shift_end=rule.shift_end_time if rule else None,
                    assignment_status="WORKING",
                    is_manually_edited=True,
                    notes=f"Backup replacement for {emp.full_name}",
                )
            )
        db.commit()
        new_schedule = {
            "employee_id": payload.replacement_employee_id,
            "employee_name": rep_emp.full_name if rep_emp else None,
            "brand_id": affected_brand_id,
            "process_id": affected_process_id,
            "status": "WORKING",
        }

    # 4. Revalidate roster & suggest backups
    conflicts = _sync_roster_validation(db, roster)
    sched_input = build_schedule_input(db, roster.month, roster.year)
    db_entries = db.query(RosterEntry).filter(RosterEntry.roster_id == roster_id).all()
    entry_data = [
        EntryData(
            employee_id=e.employee_id,
            date=e.date,
            brand_id=e.brand_id,
            process_id=e.process_id,
            shift_start=e.shift_start,
            shift_end=e.shift_end,
            assignment_status=e.assignment_status,
        )
        for e in db_entries
    ]
    backups = find_backup_candidates(
        sched_input, entry_data, payload.date, affected_brand_id, affected_process_id, payload.employee_id
    )

    date_conflicts = [c for c in conflicts if c.date == payload.date]
    return {
        "previous_schedule": previous_schedule,
        "new_schedule": new_schedule,
        "affected_date": payload.date,
        "affected_employee": emp.full_name,
        "affected_brand_id": affected_brand_id,
        "affected_process_id": affected_process_id,
        "backup_suggestions": backups,
        "date_conflicts": [_conflict_to_out(c) for c in date_conflicts],
        "total_open_conflicts": sum(1 for c in conflicts if c.resolution_status == "OPEN"),
        "roster_status": roster.status,
    }


@router.get("/rosters/{roster_id}/impact-analysis")
def get_impact_analysis(
    roster_id: int,
    employee_id: int,
    target_date: date = Query(..., alias="date"),
    db: Session = Depends(get_db),
):
    roster = db.query(Roster).filter(Roster.id == roster_id).first()
    if not roster:
        raise HTTPException(status_code=404, detail="Roster not found.")
    entry = (
        db.query(RosterEntry)
        .filter(RosterEntry.roster_id == roster_id, RosterEntry.employee_id == employee_id, RosterEntry.date == target_date)
        .first()
    )
    sched_input = build_schedule_input(db, roster.month, roster.year)
    db_entries = db.query(RosterEntry).filter(RosterEntry.roster_id == roster_id).all()
    entry_data = [
        EntryData(
            employee_id=e.employee_id,
            date=e.date,
            brand_id=e.brand_id,
            process_id=e.process_id,
            shift_start=e.shift_start,
            shift_end=e.shift_end,
            assignment_status=e.assignment_status,
        )
        for e in db_entries
    ]
    backups = []
    if entry and entry.brand_id and entry.process_id:
        backups = find_backup_candidates(sched_input, entry_data, target_date, entry.brand_id, entry.process_id, employee_id)
    return {
        "roster_id": roster_id,
        "employee_id": employee_id,
        "date": target_date,
        "current_entry": _entry_to_out(entry) if entry else None,
        "backup_suggestions": backups,
    }

