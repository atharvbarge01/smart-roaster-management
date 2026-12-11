from datetime import date, datetime, time
from typing import Optional

from sqlalchemy import (
    Boolean,
    Date,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
    Time,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


class Pod(Base):
    __tablename__ = "pods"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    name: Mapped[str] = mapped_column(String(100), unique=True, nullable=False)
    pod_lead_employee_id: Mapped[Optional[int]] = mapped_column(
        Integer,
        ForeignKey("employees.id", name="fk_pods_lead_employee", use_alter=True, ondelete="SET NULL"),
        nullable=True,
    )
    description: Mapped[Optional[str]] = mapped_column(Text, nullable=True)

    employees: Mapped[list["Employee"]] = relationship(
        "Employee",
        back_populates="pod",
        foreign_keys="Employee.pod_id",
    )
    pod_lead: Mapped[Optional["Employee"]] = relationship(
        "Employee",
        foreign_keys=[pod_lead_employee_id],
        post_update=True,
    )


class Employee(Base):
    __tablename__ = "employees"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    employee_code: Mapped[str] = mapped_column(String(30), unique=True, nullable=False)
    full_name: Mapped[str] = mapped_column(String(120), nullable=False)
    email: Mapped[str] = mapped_column(String(150), unique=True, nullable=False)
    phone: Mapped[Optional[str]] = mapped_column(String(30), nullable=True)
    designation: Mapped[str] = mapped_column(String(100), nullable=False)
    pod_id: Mapped[Optional[int]] = mapped_column(
        Integer, ForeignKey("pods.id", ondelete="SET NULL"), nullable=True, index=True
    )
    employment_status: Mapped[str] = mapped_column(String(30), default="ACTIVE", nullable=False)
    joining_date: Mapped[date] = mapped_column(Date, nullable=False)
    max_working_days_per_week: Mapped[int] = mapped_column(Integer, default=6, nullable=False)
    preferred_weekly_off: Mapped[str] = mapped_column(String(15), default="SUNDAY", nullable=False)
    skills: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    availability_status: Mapped[str] = mapped_column(String(30), default="AVAILABLE", nullable=False)

    pod: Mapped[Optional["Pod"]] = relationship(
        "Pod", back_populates="employees", foreign_keys=[pod_id]
    )
    assignments: Mapped[list["EmployeeAssignment"]] = relationship(
        "EmployeeAssignment", back_populates="employee", cascade="all, delete-orphan"
    )
    availabilities: Mapped[list["EmployeeAvailability"]] = relationship(
        "EmployeeAvailability", back_populates="employee", cascade="all, delete-orphan"
    )
    roster_entries: Mapped[list["RosterEntry"]] = relationship(
        "RosterEntry", back_populates="employee"
    )


class Brand(Base):
    __tablename__ = "brands"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    name: Mapped[str] = mapped_column(String(120), unique=True, nullable=False)
    description: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    active_status: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)

    assignments: Mapped[list["EmployeeAssignment"]] = relationship(
        "EmployeeAssignment", back_populates="brand", cascade="all, delete-orphan"
    )
    operating_rules: Mapped[list["OperatingRule"]] = relationship(
        "OperatingRule", back_populates="brand", cascade="all, delete-orphan"
    )


class Process(Base):
    __tablename__ = "processes"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    name: Mapped[str] = mapped_column(String(120), unique=True, nullable=False)
    code: Mapped[str] = mapped_column(String(20), unique=True, nullable=False)
    description: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    active_status: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)

    assignments: Mapped[list["EmployeeAssignment"]] = relationship(
        "EmployeeAssignment", back_populates="process", cascade="all, delete-orphan"
    )
    operating_rules: Mapped[list["OperatingRule"]] = relationship(
        "OperatingRule", back_populates="process", cascade="all, delete-orphan"
    )


class EmployeeAssignment(Base):
    __tablename__ = "employee_assignments"
    __table_args__ = (
        UniqueConstraint("employee_id", "brand_id", "process_id", "start_date", name="uq_emp_brand_proc_start"),
        Index("ix_assignment_emp_active", "employee_id", "active_status"),
        Index("ix_assignment_brand_proc", "brand_id", "process_id"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    employee_id: Mapped[int] = mapped_column(Integer, ForeignKey("employees.id", ondelete="CASCADE"), nullable=False)
    brand_id: Mapped[int] = mapped_column(Integer, ForeignKey("brands.id", ondelete="CASCADE"), nullable=False)
    process_id: Mapped[int] = mapped_column(Integer, ForeignKey("processes.id", ondelete="CASCADE"), nullable=False)
    start_date: Mapped[date] = mapped_column(Date, nullable=False)
    end_date: Mapped[Optional[date]] = mapped_column(Date, nullable=True)
    assignment_type: Mapped[str] = mapped_column(String(20), default="PRIMARY", nullable=False)
    active_status: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)

    employee: Mapped["Employee"] = relationship("Employee", back_populates="assignments")
    brand: Mapped["Brand"] = relationship("Brand", back_populates="assignments")
    process: Mapped["Process"] = relationship("Process", back_populates="assignments")


class OperatingRule(Base):
    __tablename__ = "operating_rules"
    __table_args__ = (
        UniqueConstraint("brand_id", "process_id", "effective_from", name="uq_rule_brand_proc_eff"),
        Index("ix_rule_brand_proc", "brand_id", "process_id"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    brand_id: Mapped[int] = mapped_column(Integer, ForeignKey("brands.id", ondelete="CASCADE"), nullable=False)
    process_id: Mapped[int] = mapped_column(Integer, ForeignKey("processes.id", ondelete="CASCADE"), nullable=False)
    operating_type: Mapped[str] = mapped_column(String(30), default="ALL_DAYS", nullable=False)
    sunday_working: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    public_holiday_working: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    min_staff_required: Mapped[int] = mapped_column(Integer, default=1, nullable=False)
    max_staff_required: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    shift_start_time: Mapped[time] = mapped_column(Time, default=time(9, 0), nullable=False)
    shift_end_time: Mapped[time] = mapped_column(Time, default=time(18, 0), nullable=False)
    effective_from: Mapped[date] = mapped_column(Date, nullable=False)
    effective_until: Mapped[Optional[date]] = mapped_column(Date, nullable=True)

    brand: Mapped["Brand"] = relationship("Brand", back_populates="operating_rules")
    process: Mapped["Process"] = relationship("Process", back_populates="operating_rules")


class EmployeeAvailability(Base):
    __tablename__ = "employee_availabilities"
    __table_args__ = (
        Index("ix_avail_emp_date", "employee_id", "date"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    employee_id: Mapped[int] = mapped_column(Integer, ForeignKey("employees.id", ondelete="CASCADE"), nullable=False)
    date: Mapped[date] = mapped_column(Date, nullable=False)
    availability_type: Mapped[str] = mapped_column(String(30), nullable=False)
    reason: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    approval_status: Mapped[str] = mapped_column(String(20), default="APPROVED", nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, nullable=False)

    employee: Mapped["Employee"] = relationship("Employee", back_populates="availabilities")


class PublicHoliday(Base):
    __tablename__ = "public_holidays"
    __table_args__ = (
        UniqueConstraint("holiday_date", "applicable_location", name="uq_holiday_date_loc"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    holiday_name: Mapped[str] = mapped_column(String(120), nullable=False)
    holiday_date: Mapped[date] = mapped_column(Date, nullable=False, index=True)
    applicable_location: Mapped[str] = mapped_column(String(80), default="ALL", nullable=False)
    description: Mapped[Optional[str]] = mapped_column(Text, nullable=True)


class Roster(Base):
    __tablename__ = "rosters"
    __table_args__ = (
        UniqueConstraint("month", "year", name="uq_roster_month_year"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    month: Mapped[int] = mapped_column(Integer, nullable=False)
    year: Mapped[int] = mapped_column(Integer, nullable=False)
    status: Mapped[str] = mapped_column(String(20), default="DRAFT", nullable=False)
    generated_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, nullable=False)
    last_updated_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)
    created_by: Mapped[str] = mapped_column(String(100), default="Operations Manager", nullable=False)
    summary_notes: Mapped[Optional[str]] = mapped_column(Text, nullable=True)

    entries: Mapped[list["RosterEntry"]] = relationship(
        "RosterEntry", back_populates="roster", cascade="all, delete-orphan"
    )
    conflicts: Mapped[list["Conflict"]] = relationship(
        "Conflict", back_populates="roster", cascade="all, delete-orphan"
    )


class RosterEntry(Base):
    __tablename__ = "roster_entries"
    __table_args__ = (
        Index("ix_entry_roster_date", "roster_id", "date"),
        Index("ix_entry_roster_emp", "roster_id", "employee_id"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    roster_id: Mapped[int] = mapped_column(Integer, ForeignKey("rosters.id", ondelete="CASCADE"), nullable=False)
    employee_id: Mapped[int] = mapped_column(Integer, ForeignKey("employees.id", ondelete="RESTRICT"), nullable=False)
    date: Mapped[date] = mapped_column(Date, nullable=False)
    brand_id: Mapped[Optional[int]] = mapped_column(Integer, ForeignKey("brands.id", ondelete="SET NULL"), nullable=True)
    process_id: Mapped[Optional[int]] = mapped_column(Integer, ForeignKey("processes.id", ondelete="SET NULL"), nullable=True)
    shift_start: Mapped[Optional[time]] = mapped_column(Time, nullable=True)
    shift_end: Mapped[Optional[time]] = mapped_column(Time, nullable=True)
    assignment_status: Mapped[str] = mapped_column(String(20), default="WORKING", nullable=False)
    is_manually_edited: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    notes: Mapped[Optional[str]] = mapped_column(Text, nullable=True)

    roster: Mapped["Roster"] = relationship("Roster", back_populates="entries")
    employee: Mapped["Employee"] = relationship("Employee", back_populates="roster_entries")
    brand: Mapped[Optional["Brand"]] = relationship("Brand")
    process: Mapped[Optional["Process"]] = relationship("Process")


class Conflict(Base):
    __tablename__ = "conflicts"
    __table_args__ = (
        Index("ix_conflict_roster_status", "roster_id", "resolution_status"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    roster_id: Mapped[int] = mapped_column(Integer, ForeignKey("rosters.id", ondelete="CASCADE"), nullable=False)
    date: Mapped[date] = mapped_column(Date, nullable=False)
    employee_id: Mapped[Optional[int]] = mapped_column(Integer, ForeignKey("employees.id", ondelete="SET NULL"), nullable=True)
    brand_id: Mapped[Optional[int]] = mapped_column(Integer, ForeignKey("brands.id", ondelete="SET NULL"), nullable=True)
    process_id: Mapped[Optional[int]] = mapped_column(Integer, ForeignKey("processes.id", ondelete="SET NULL"), nullable=True)
    conflict_type: Mapped[str] = mapped_column(String(50), nullable=False)
    severity: Mapped[str] = mapped_column(String(20), nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False)
    suggested_resolution: Mapped[str] = mapped_column(Text, nullable=False)
    ai_explanation: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    resolution_status: Mapped[str] = mapped_column(String(20), default="OPEN", nullable=False)

    roster: Mapped["Roster"] = relationship("Roster", back_populates="conflicts")
    employee: Mapped[Optional["Employee"]] = relationship("Employee")
    brand: Mapped[Optional["Brand"]] = relationship("Brand")
    process: Mapped[Optional["Process"]] = relationship("Process")

