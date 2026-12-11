from datetime import date
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import (
    Brand,
    Employee,
    EmployeeAssignment,
    EmployeeAvailability,
    OperatingRule,
    Pod,
    Process,
    PublicHoliday,
)
from app.schemas import (
    AssignmentCreate,
    AssignmentOut,
    AssignmentUpdate,
    AvailabilityCreate,
    AvailabilityOut,
    AvailabilityUpdate,
    BrandCreate,
    BrandOut,
    BrandUpdate,
    EmployeeCreate,
    EmployeeOut,
    EmployeeUpdate,
    OperatingRuleCreate,
    OperatingRuleOut,
    OperatingRuleUpdate,
    PodCreate,
    PodOut,
    PodUpdate,
    ProcessCreate,
    ProcessOut,
    ProcessUpdate,
    PublicHolidayCreate,
    PublicHolidayOut,
)

router = APIRouter()


# ===================== PODS =====================
@router.get("/pods", response_model=list[PodOut])
def list_pods(db: Session = Depends(get_db)):
    pods = db.query(Pod).order_by(Pod.id).all()
    result = []
    for p in pods:
        lead_name = p.pod_lead.full_name if p.pod_lead else None
        emp_count = db.query(Employee).filter(Employee.pod_id == p.id, Employee.employment_status == "ACTIVE").count()
        result.append(
            PodOut(
                id=p.id,
                name=p.name,
                pod_lead_employee_id=p.pod_lead_employee_id,
                description=p.description,
                pod_lead_name=lead_name,
                employee_count=emp_count,
            )
        )
    return result


@router.post("/pods", response_model=PodOut, status_code=status.HTTP_201_CREATED)
def create_pod(payload: PodCreate, db: Session = Depends(get_db)):
    if db.query(Pod).filter(Pod.name == payload.name).first():
        raise HTTPException(status_code=400, detail="Pod with this name already exists.")
    if payload.pod_lead_employee_id:
        if not db.query(Employee).filter(Employee.id == payload.pod_lead_employee_id).first():
            raise HTTPException(status_code=404, detail="Pod lead employee not found.")
    pod = Pod(**payload.model_dump())
    db.add(pod)
    db.commit()
    db.refresh(pod)
    return PodOut(
        id=pod.id,
        name=pod.name,
        pod_lead_employee_id=pod.pod_lead_employee_id,
        description=pod.description,
        pod_lead_name=pod.pod_lead.full_name if pod.pod_lead else None,
        employee_count=0,
    )


@router.put("/pods/{pod_id}", response_model=PodOut)
def update_pod(pod_id: int, payload: PodUpdate, db: Session = Depends(get_db)):
    pod = db.query(Pod).filter(Pod.id == pod_id).first()
    if not pod:
        raise HTTPException(status_code=404, detail="Pod not found.")
    data = payload.model_dump(exclude_unset=True)
    if "pod_lead_employee_id" in data and data["pod_lead_employee_id"] is not None:
        if not db.query(Employee).filter(Employee.id == data["pod_lead_employee_id"]).first():
            raise HTTPException(status_code=404, detail="Pod lead employee not found.")
    for k, v in data.items():
        setattr(pod, k, v)
    db.commit()
    db.refresh(pod)
    emp_count = db.query(Employee).filter(Employee.pod_id == pod.id, Employee.employment_status == "ACTIVE").count()
    return PodOut(
        id=pod.id,
        name=pod.name,
        pod_lead_employee_id=pod.pod_lead_employee_id,
        description=pod.description,
        pod_lead_name=pod.pod_lead.full_name if pod.pod_lead else None,
        employee_count=emp_count,
    )


# ===================== EMPLOYEES =====================
@router.get("/employees", response_model=list[EmployeeOut])
def list_employees(
    search: Optional[str] = None,
    pod_id: Optional[int] = None,
    brand_id: Optional[int] = None,
    process_id: Optional[int] = None,
    employment_status: Optional[str] = None,
    db: Session = Depends(get_db),
):
    q = db.query(Employee)
    if pod_id is not None:
        q = q.filter(Employee.pod_id == pod_id)
    if employment_status:
        q = q.filter(Employee.employment_status == employment_status)
    if search:
        like = f"%{search}%"
        q = q.filter(
            (Employee.full_name.ilike(like))
            | (Employee.email.ilike(like))
            | (Employee.employee_code.ilike(like))
            | (Employee.designation.ilike(like))
        )
    if brand_id is not None or process_id is not None:
        aq = db.query(EmployeeAssignment.employee_id).filter(EmployeeAssignment.active_status == True)
        if brand_id is not None:
            aq = aq.filter(EmployeeAssignment.brand_id == brand_id)
        if process_id is not None:
            aq = aq.filter(EmployeeAssignment.process_id == process_id)
        emp_ids = [row[0] for row in aq.distinct().all()]
        q = q.filter(Employee.id.in_(emp_ids))

    employees = q.order_by(Employee.id).all()
    return [
        EmployeeOut(
            **{c.name: getattr(e, c.name) for c in Employee.__table__.columns},
            pod_name=e.pod.name if e.pod else None,
        )
        for e in employees
    ]


@router.get("/employees/{emp_id}", response_model=EmployeeOut)
def get_employee(emp_id: int, db: Session = Depends(get_db)):
    e = db.query(Employee).filter(Employee.id == emp_id).first()
    if not e:
        raise HTTPException(status_code=404, detail="Employee not found.")
    return EmployeeOut(
        **{c.name: getattr(e, c.name) for c in Employee.__table__.columns},
        pod_name=e.pod.name if e.pod else None,
    )


@router.post("/employees", response_model=EmployeeOut, status_code=status.HTTP_201_CREATED)
def create_employee(payload: EmployeeCreate, db: Session = Depends(get_db)):
    if db.query(Employee).filter(Employee.email == payload.email).first():
        raise HTTPException(status_code=400, detail="Employee email already exists.")
    if db.query(Employee).filter(Employee.employee_code == payload.employee_code).first():
        raise HTTPException(status_code=400, detail="Employee code already exists.")
    if payload.pod_id and not db.query(Pod).filter(Pod.id == payload.pod_id).first():
        raise HTTPException(status_code=404, detail="Pod not found.")
    emp = Employee(**payload.model_dump())
    db.add(emp)
    db.commit()
    db.refresh(emp)
    return EmployeeOut(
        **{c.name: getattr(emp, c.name) for c in Employee.__table__.columns},
        pod_name=emp.pod.name if emp.pod else None,
    )


@router.put("/employees/{emp_id}", response_model=EmployeeOut)
def update_employee(emp_id: int, payload: EmployeeUpdate, db: Session = Depends(get_db)):
    emp = db.query(Employee).filter(Employee.id == emp_id).first()
    if not emp:
        raise HTTPException(status_code=404, detail="Employee not found.")
    data = payload.model_dump(exclude_unset=True)
    if "pod_id" in data and data["pod_id"] is not None:
        if not db.query(Pod).filter(Pod.id == data["pod_id"]).first():
            raise HTTPException(status_code=404, detail="Pod not found.")
    for k, v in data.items():
        setattr(emp, k, v)
    db.commit()
    db.refresh(emp)
    return EmployeeOut(
        **{c.name: getattr(emp, c.name) for c in Employee.__table__.columns},
        pod_name=emp.pod.name if emp.pod else None,
    )


@router.delete("/employees/{emp_id}")
def deactivate_employee(emp_id: int, db: Session = Depends(get_db)):
    """Soft-deactivate employee so historical roster records remain intact."""
    emp = db.query(Employee).filter(Employee.id == emp_id).first()
    if not emp:
        raise HTTPException(status_code=404, detail="Employee not found.")
    emp.employment_status = "INACTIVE"
    emp.availability_status = "UNAVAILABLE"
    db.commit()
    return {"message": f"Employee {emp.full_name} deactivated. Historical roster records preserved."}


# ===================== BRANDS =====================
@router.get("/brands", response_model=list[BrandOut])
def list_brands(active_only: bool = False, db: Session = Depends(get_db)):
    q = db.query(Brand)
    if active_only:
        q = q.filter(Brand.active_status == True)
    return q.order_by(Brand.id).all()


@router.post("/brands", response_model=BrandOut, status_code=status.HTTP_201_CREATED)
def create_brand(payload: BrandCreate, db: Session = Depends(get_db)):
    if db.query(Brand).filter(Brand.name == payload.name).first():
        raise HTTPException(status_code=400, detail="Brand already exists.")
    brand = Brand(**payload.model_dump())
    db.add(brand)
    db.commit()
    db.refresh(brand)
    return brand


@router.put("/brands/{brand_id}", response_model=BrandOut)
def update_brand(brand_id: int, payload: BrandUpdate, db: Session = Depends(get_db)):
    brand = db.query(Brand).filter(Brand.id == brand_id).first()
    if not brand:
        raise HTTPException(status_code=404, detail="Brand not found.")
    for k, v in payload.model_dump(exclude_unset=True).items():
        setattr(brand, k, v)
    db.commit()
    db.refresh(brand)
    return brand


@router.delete("/brands/{brand_id}")
def deactivate_brand(brand_id: int, db: Session = Depends(get_db)):
    brand = db.query(Brand).filter(Brand.id == brand_id).first()
    if not brand:
        raise HTTPException(status_code=404, detail="Brand not found.")
    brand.active_status = False
    db.commit()
    return {"message": f"Brand {brand.name} deactivated."}


# ===================== PROCESSES =====================
@router.get("/processes", response_model=list[ProcessOut])
def list_processes(active_only: bool = False, db: Session = Depends(get_db)):
    q = db.query(Process)
    if active_only:
        q = q.filter(Process.active_status == True)
    return q.order_by(Process.id).all()


@router.post("/processes", response_model=ProcessOut, status_code=status.HTTP_201_CREATED)
def create_process(payload: ProcessCreate, db: Session = Depends(get_db)):
    if db.query(Process).filter((Process.name == payload.name) | (Process.code == payload.code)).first():
        raise HTTPException(status_code=400, detail="Process name or code already exists.")
    proc = Process(**payload.model_dump())
    db.add(proc)
    db.commit()
    db.refresh(proc)
    return proc


@router.put("/processes/{process_id}", response_model=ProcessOut)
def update_process(process_id: int, payload: ProcessUpdate, db: Session = Depends(get_db)):
    proc = db.query(Process).filter(Process.id == process_id).first()
    if not proc:
        raise HTTPException(status_code=404, detail="Process not found.")
    for k, v in payload.model_dump(exclude_unset=True).items():
        setattr(proc, k, v)
    db.commit()
    db.refresh(proc)
    return proc


# ===================== ASSIGNMENTS =====================
def _to_assignment_out(a: EmployeeAssignment) -> AssignmentOut:
    return AssignmentOut(
        id=a.id,
        employee_id=a.employee_id,
        brand_id=a.brand_id,
        process_id=a.process_id,
        start_date=a.start_date,
        end_date=a.end_date,
        assignment_type=a.assignment_type,
        active_status=a.active_status,
        employee_name=a.employee.full_name if a.employee else None,
        brand_name=a.brand.name if a.brand else None,
        process_name=a.process.name if a.process else None,
        process_code=a.process.code if a.process else None,
    )


@router.get("/assignments", response_model=list[AssignmentOut])
def list_assignments(
    employee_id: Optional[int] = None,
    brand_id: Optional[int] = None,
    process_id: Optional[int] = None,
    active_only: bool = False,
    db: Session = Depends(get_db),
):
    q = db.query(EmployeeAssignment)
    if employee_id is not None:
        q = q.filter(EmployeeAssignment.employee_id == employee_id)
    if brand_id is not None:
        q = q.filter(EmployeeAssignment.brand_id == brand_id)
    if process_id is not None:
        q = q.filter(EmployeeAssignment.process_id == process_id)
    if active_only:
        q = q.filter(EmployeeAssignment.active_status == True)
    return [_to_assignment_out(a) for a in q.order_by(EmployeeAssignment.id).all()]


@router.post("/assignments", response_model=AssignmentOut, status_code=status.HTTP_201_CREATED)
def create_assignment(payload: AssignmentCreate, db: Session = Depends(get_db)):
    emp = db.query(Employee).filter(Employee.id == payload.employee_id).first()
    if not emp or emp.employment_status != "ACTIVE":
        raise HTTPException(status_code=400, detail="Employee does not exist or is inactive.")
    brand = db.query(Brand).filter(Brand.id == payload.brand_id).first()
    if not brand or not brand.active_status:
        raise HTTPException(status_code=400, detail="Brand does not exist or is inactive.")
    proc = db.query(Process).filter(Process.id == payload.process_id).first()
    if not proc or not proc.active_status:
        raise HTTPException(status_code=400, detail="Process does not exist or is inactive.")
    existing = (
        db.query(EmployeeAssignment)
        .filter(
            EmployeeAssignment.employee_id == payload.employee_id,
            EmployeeAssignment.brand_id == payload.brand_id,
            EmployeeAssignment.process_id == payload.process_id,
            EmployeeAssignment.active_status == True,
        )
        .first()
    )
    if existing:
        raise HTTPException(status_code=400, detail="Active assignment for this employee, brand, and process already exists.")
    a = EmployeeAssignment(**payload.model_dump())
    db.add(a)
    db.commit()
    db.refresh(a)
    return _to_assignment_out(a)


@router.put("/assignments/{assignment_id}", response_model=AssignmentOut)
def update_assignment(assignment_id: int, payload: AssignmentUpdate, db: Session = Depends(get_db)):
    a = db.query(EmployeeAssignment).filter(EmployeeAssignment.id == assignment_id).first()
    if not a:
        raise HTTPException(status_code=404, detail="Assignment not found.")
    for k, v in payload.model_dump(exclude_unset=True).items():
        setattr(a, k, v)
    db.commit()
    db.refresh(a)
    return _to_assignment_out(a)


@router.delete("/assignments/{assignment_id}")
def delete_assignment(assignment_id: int, db: Session = Depends(get_db)):
    a = db.query(EmployeeAssignment).filter(EmployeeAssignment.id == assignment_id).first()
    if not a:
        raise HTTPException(status_code=404, detail="Assignment not found.")
    a.active_status = False
    a.end_date = date.today()
    db.commit()
    return {"message": "Assignment deactivated and historical record preserved."}


# ===================== OPERATING RULES =====================
def _to_rule_out(r: OperatingRule) -> OperatingRuleOut:
    return OperatingRuleOut(
        id=r.id,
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
        brand_name=r.brand.name if r.brand else None,
        process_name=r.process.name if r.process else None,
        process_code=r.process.code if r.process else None,
    )


@router.get("/operating-rules", response_model=list[OperatingRuleOut])
def list_operating_rules(brand_id: Optional[int] = None, process_id: Optional[int] = None, db: Session = Depends(get_db)):
    q = db.query(OperatingRule)
    if brand_id is not None:
        q = q.filter(OperatingRule.brand_id == brand_id)
    if process_id is not None:
        q = q.filter(OperatingRule.process_id == process_id)
    return [_to_rule_out(r) for r in q.order_by(OperatingRule.brand_id, OperatingRule.process_id).all()]


@router.post("/operating-rules", response_model=OperatingRuleOut, status_code=status.HTTP_201_CREATED)
def create_operating_rule(payload: OperatingRuleCreate, db: Session = Depends(get_db)):
    if not db.query(Brand).filter(Brand.id == payload.brand_id).first():
        raise HTTPException(status_code=404, detail="Brand not found.")
    if not db.query(Process).filter(Process.id == payload.process_id).first():
        raise HTTPException(status_code=404, detail="Process not found.")
    rule = OperatingRule(**payload.model_dump())
    db.add(rule)
    db.commit()
    db.refresh(rule)
    return _to_rule_out(rule)


@router.put("/operating-rules/{rule_id}", response_model=OperatingRuleOut)
def update_operating_rule(rule_id: int, payload: OperatingRuleUpdate, db: Session = Depends(get_db)):
    rule = db.query(OperatingRule).filter(OperatingRule.id == rule_id).first()
    if not rule:
        raise HTTPException(status_code=404, detail="Operating rule not found.")
    for k, v in payload.model_dump(exclude_unset=True).items():
        setattr(rule, k, v)
    db.commit()
    db.refresh(rule)
    return _to_rule_out(rule)


@router.delete("/operating-rules/{rule_id}")
def delete_operating_rule(rule_id: int, db: Session = Depends(get_db)):
    rule = db.query(OperatingRule).filter(OperatingRule.id == rule_id).first()
    if not rule:
        raise HTTPException(status_code=404, detail="Operating rule not found.")
    db.delete(rule)
    db.commit()
    return {"message": "Operating rule deleted."}


# ===================== AVAILABILITY =====================
@router.get("/availability", response_model=list[AvailabilityOut])
def list_availability(
    employee_id: Optional[int] = None,
    month: Optional[int] = Query(None, ge=1, le=12),
    year: Optional[int] = Query(None, ge=2024, le=2035),
    availability_type: Optional[str] = None,
    db: Session = Depends(get_db),
):
    q = db.query(EmployeeAvailability)
    if employee_id is not None:
        q = q.filter(EmployeeAvailability.employee_id == employee_id)
    if availability_type:
        q = q.filter(EmployeeAvailability.availability_type == availability_type)
    if month and year:
        import calendar
        last_day = calendar.monthrange(year, month)[1]
        q = q.filter(
            EmployeeAvailability.date >= date(year, month, 1),
            EmployeeAvailability.date <= date(year, month, last_day),
        )
    rows = q.order_by(EmployeeAvailability.date.desc()).all()
    return [
        AvailabilityOut(
            id=r.id,
            employee_id=r.employee_id,
            date=r.date,
            availability_type=r.availability_type,
            reason=r.reason,
            approval_status=r.approval_status,
            created_at=r.created_at,
            employee_name=r.employee.full_name if r.employee else None,
        )
        for r in rows
    ]


@router.post("/availability", response_model=AvailabilityOut, status_code=status.HTTP_201_CREATED)
def create_availability(payload: AvailabilityCreate, db: Session = Depends(get_db)):
    emp = db.query(Employee).filter(Employee.id == payload.employee_id).first()
    if not emp:
        raise HTTPException(status_code=404, detail="Employee not found.")
    avail = EmployeeAvailability(**payload.model_dump())
    db.add(avail)
    db.commit()
    db.refresh(avail)
    return AvailabilityOut(
        id=avail.id,
        employee_id=avail.employee_id,
        date=avail.date,
        availability_type=avail.availability_type,
        reason=avail.reason,
        approval_status=avail.approval_status,
        created_at=avail.created_at,
        employee_name=emp.full_name,
    )


@router.put("/availability/{avail_id}", response_model=AvailabilityOut)
def update_availability(avail_id: int, payload: AvailabilityUpdate, db: Session = Depends(get_db)):
    avail = db.query(EmployeeAvailability).filter(EmployeeAvailability.id == avail_id).first()
    if not avail:
        raise HTTPException(status_code=404, detail="Availability record not found.")
    for k, v in payload.model_dump(exclude_unset=True).items():
        setattr(avail, k, v)
    db.commit()
    db.refresh(avail)
    return AvailabilityOut(
        id=avail.id,
        employee_id=avail.employee_id,
        date=avail.date,
        availability_type=avail.availability_type,
        reason=avail.reason,
        approval_status=avail.approval_status,
        created_at=avail.created_at,
        employee_name=avail.employee.full_name if avail.employee else None,
    )


@router.delete("/availability/{avail_id}")
def delete_availability(avail_id: int, db: Session = Depends(get_db)):
    avail = db.query(EmployeeAvailability).filter(EmployeeAvailability.id == avail_id).first()
    if not avail:
        raise HTTPException(status_code=404, detail="Availability record not found.")
    db.delete(avail)
    db.commit()
    return {"message": "Availability record removed."}


# ===================== PUBLIC HOLIDAYS =====================
@router.get("/holidays", response_model=list[PublicHolidayOut])
def list_holidays(db: Session = Depends(get_db)):
    return db.query(PublicHoliday).order_by(PublicHoliday.holiday_date).all()


@router.post("/holidays", response_model=PublicHolidayOut, status_code=status.HTTP_201_CREATED)
def create_holiday(payload: PublicHolidayCreate, db: Session = Depends(get_db)):
    h = PublicHoliday(**payload.model_dump())
    db.add(h)
    db.commit()
    db.refresh(h)
    return h


@router.delete("/holidays/{holiday_id}")
def delete_holiday(holiday_id: int, db: Session = Depends(get_db)):
    h = db.query(PublicHoliday).filter(PublicHoliday.id == holiday_id).first()
    if not h:
        raise HTTPException(status_code=404, detail="Holiday not found.")
    db.delete(h)
    db.commit()
    return {"message": "Holiday deleted."}

