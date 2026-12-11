import csv
import io
from openpyxl import Workbook
from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session

from app.api.roster_api import _compute_coverage
from app.database import get_db
from app.models import Conflict, Roster, RosterEntry

router = APIRouter()


def _build_export_rows(db: Session, roster: Roster, report_type: str) -> tuple[list[str], list[list]]:
    if report_type == "conflicts":
        conflicts = db.query(Conflict).filter(Conflict.roster_id == roster.id).order_by(Conflict.date).all()
        headers = ["Date", "Severity", "Type", "Employee", "Brand", "Process", "Status", "Description", "Suggested Resolution"]
        rows = [
            [
                c.date.isoformat(),
                c.severity,
                c.conflict_type,
                c.employee.full_name if c.employee else "-",
                c.brand.name if c.brand else "-",
                c.process.name if c.process else "-",
                c.resolution_status,
                c.description,
                c.suggested_resolution,
            ]
            for c in conflicts
        ]
        return headers, rows

    if report_type == "coverage":
        cov = _compute_coverage(db, roster)
        headers = ["Brand", "Process", "Operating Type", "Min Staff", "Operating Days", "Covered Days", "Gap Days", "Coverage %"]
        rows = [
            [
                r["brand_name"],
                r["process_name"],
                r["operating_type"],
                r["min_staff_required"],
                r["operating_days"],
                r["fully_covered_days"],
                r["gap_days"],
                f"{r['coverage_percentage']}%",
            ]
            for r in cov
        ]
        return headers, rows

    entries = db.query(RosterEntry).filter(RosterEntry.roster_id == roster.id).order_by(RosterEntry.date, RosterEntry.employee_id).all()
    if report_type == "brand":
        entries = [e for e in entries if e.brand_id is not None]
        entries.sort(key=lambda e: (e.brand.name if e.brand else "", e.date))
    elif report_type == "employee":
        entries.sort(key=lambda e: (e.employee.full_name if e.employee else "", e.date))

    headers = ["Date", "Employee", "Pod", "Status", "Brand", "Process", "Shift Start", "Shift End", "Manually Edited", "Notes"]
    rows = [
        [
            e.date.isoformat(),
            e.employee.full_name if e.employee else str(e.employee_id),
            e.employee.pod.name if (e.employee and e.employee.pod) else "-",
            e.assignment_status,
            e.brand.name if e.brand else "-",
            e.process.name if e.process else "-",
            e.shift_start.strftime("%H:%M") if e.shift_start else "-",
            e.shift_end.strftime("%H:%M") if e.shift_end else "-",
            "Yes" if e.is_manually_edited else "No",
            e.notes or "",
        ]
        for e in entries
    ]
    return headers, rows


@router.get("/exports/{roster_id}")
def export_roster(
    roster_id: int,
    report_type: str = Query("monthly", pattern="^(monthly|employee|brand|coverage|conflicts)$"),
    fmt: str = Query("csv", pattern="^(csv|xlsx)$"),
    db: Session = Depends(get_db),
):
    roster = db.query(Roster).filter(Roster.id == roster_id).first()
    if not roster:
        raise HTTPException(status_code=404, detail="Roster not found.")

    headers, rows = _build_export_rows(db, roster, report_type)
    filename = f"rosteriq_{report_type}_{roster.year}_{roster.month:02d}.{fmt}"

    if fmt == "csv":
        buf = io.StringIO()
        writer = csv.writer(buf)
        writer.writerow(headers)
        writer.writerows(rows)
        buf.seek(0)
        return StreamingResponse(
            iter([buf.getvalue()]),
            media_type="text/csv",
            headers={"Content-Disposition": f'attachment; filename="{filename}"'},
        )

    wb = Workbook()
    ws = wb.active
    ws.title = report_type.capitalize()
    ws.append(headers)
    for r in rows:
        ws.append(r)
    out = io.BytesIO()
    wb.save(out)
    out.seek(0)
    return StreamingResponse(
        out,
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )

