from datetime import date
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.database import Base, get_db
from app.main import app
from app.services.seed import seed_database


def _make_client(db_url: str):
    engine = create_engine(db_url, connect_args={"check_same_thread": False})
    TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
    Base.metadata.create_all(bind=engine)
    db = TestingSessionLocal()
    seed_database(db)
    db.close()

    def override_get_db():
        s = TestingSessionLocal()
        try:
            yield s
        finally:
            s.close()

    app.dependency_overrides[get_db] = override_get_db
    return TestClient(app)


def test_full_operations_manager_e2e_and_persistence(tmp_path):
    db_path = tmp_path / "qa_persist.db"
    db_url = f"sqlite:///{db_path}"

    with _make_client(db_url) as c:
        # 1. Employee creation
        emp_res = c.post(
            "/api/employees",
            json={
                "employee_code": "EMP-QA1",
                "full_name": "QA Test Manager",
                "email": "qa.manager@rosteriq.io",
                "phone": "+91-9999900001",
                "designation": "QA Specialist",
                "pod_id": 1,
                "employment_status": "ACTIVE",
                "joining_date": "2026-01-15",
                "max_working_days_per_week": 5,
                "preferred_weekly_off": "SUNDAY",
                "skills": "CS,ACC",
            },
        )
        assert emp_res.status_code == 201, emp_res.text
        emp_id = emp_res.json()["id"]

        # 2. Brand creation
        brand_res = c.post(
            "/api/brands",
            json={
                "name": "QABrand",
                "description": "QA end-to-end test brand",
                "active_status": True,
            },
        )
        assert brand_res.status_code == 201, brand_res.text
        brand_id = brand_res.json()["id"]

        # Get CS process id
        procs = c.get("/api/processes").json()
        cs_proc_id = next(p["id"] for p in procs if p["code"] == "CS")

        # 3. Operating rule creation for QABrand + CS (weekdays only, min_staff=1)
        rule_res = c.post(
            "/api/operating-rules",
            json={
                "brand_id": brand_id,
                "process_id": cs_proc_id,
                "operating_type": "WEEKDAYS_ONLY",
                "sunday_working": False,
                "public_holiday_working": False,
                "min_staff_required": 1,
                "max_staff_required": 2,
                "shift_start_time": "09:00:00",
                "shift_end_time": "18:00:00",
                "effective_from": "2026-01-01",
            },
        )
        assert rule_res.status_code == 201, rule_res.text

        # 4. Process assignment (assign QA Test Manager to QABrand + CS)
        assign_res = c.post(
            "/api/assignments",
            json={
                "employee_id": emp_id,
                "brand_id": brand_id,
                "process_id": cs_proc_id,
                "start_date": "2026-01-01",
                "assignment_type": "PRIMARY",
                "active_status": True,
            },
        )
        assert assign_res.status_code == 201, assign_res.text

        # 5. Availability management (create PENDING leave then APPROVE it)
        avail_res = c.post(
            "/api/availability",
            json={
                "employee_id": emp_id,
                "date": "2026-12-15",
                "availability_type": "PLANNED_LEAVE",
                "reason": "QA Leave Test",
                "approval_status": "PENDING",
            },
        )
        assert avail_res.status_code == 201, avail_res.text
        avail_id = avail_res.json()["id"]
        approve_res = c.put(f"/api/availability/{avail_id}", json={"approval_status": "APPROVED"})
        assert approve_res.status_code == 200
        assert approve_res.json()["approval_status"] == "APPROVED"

        # 6. Monthly roster generation (Dec 2026)
        gen_res = c.post("/api/rosters/generate", json={"month": 12, "year": 2026, "overwrite_existing": True})
        assert gen_res.status_code == 201, gen_res.text
        roster = gen_res.json()
        roster_id = roster["id"]

        # Verify QA employee is LEAVE on 2026-12-15 and QABrand has a COVERAGE_GAP on 2026-12-15
        dec15_entry = next(
            e for e in roster["entries"] if e["employee_id"] == emp_id and e["date"] == "2026-12-15"
        )
        assert dec15_entry["assignment_status"] == "LEAVE"

        # 7. Conflict detection
        conflicts = c.get(f"/api/conflicts?roster_id={roster_id}&brand_id={brand_id}").json()
        assert any(cf["date"] == "2026-12-15" and cf["conflict_type"] == "COVERAGE_GAP" for cf in conflicts)

        # 8. Manual editing (verify hard constraint blocks scheduling employee on approved leave without override)
        blocked_edit = c.put(
            f"/api/rosters/{roster_id}/entries/{dec15_entry['id']}",
            json={"assignment_status": "WORKING", "brand_id": brand_id, "process_id": cs_proc_id},
        )
        assert blocked_edit.status_code == 400

        # Valid manual edit on a non-leave working entry
        qa_work_entry = next(
            e for e in roster["entries"] if e["employee_id"] == emp_id and e["assignment_status"] == "WORKING"
        )
        edit_res = c.put(
            f"/api/rosters/{roster_id}/entries/{qa_work_entry['id']}",
            json={"assignment_status": "WORKING", "brand_id": brand_id, "process_id": cs_proc_id, "notes": "QA verified"},
        )
        assert edit_res.status_code == 200
        assert edit_res.json()["entry"]["is_manually_edited"] is True

        # 9. Change-impact analysis on another working day
        another_work = next(
            e
            for e in roster["entries"]
            if e["employee_id"] == emp_id and e["assignment_status"] == "WORKING" and e["date"] != qa_work_entry["date"]
        )
        impact_check = c.get(
            f"/api/rosters/{roster_id}/impact-analysis?employee_id={emp_id}&date={another_work['date']}"
        )
        assert impact_check.status_code == 200
        impact_apply = c.post(
            f"/api/rosters/{roster_id}/availability-change",
            json={
                "employee_id": emp_id,
                "date": another_work["date"],
                "availability_type": "UNAVAILABLE",
                "reason": "QA emergency",
                "apply_replacement": False,
            },
        )
        assert impact_apply.status_code == 200
        assert impact_apply.json()["previous_schedule"]["status"] == "WORKING"

        # 10. Roster publishing blocked while CRITICAL conflicts exist
        pub_blocked = c.post(f"/api/rosters/{roster_id}/publish")
        assert pub_blocked.status_code == 400

        # Create a clean month (March 2026) with no leaves and sufficient staff, or test publish on a clean roster
        # Let's test publish on a brand-new clean client? Actually let's test Feb 2027 (no seeded leaves!)
        # Wait: UrbanCart has CS + ACC with 1 primary employee (Priya) so UrbanCart ACC has conflicts every day!
        # Let's check: if we resolve or test publish on a month where we check publish behavior.
    app.dependency_overrides.clear()

    # 11. Simulate app refresh / restart against SAME SQLite DB file & verify all data persists
    with _make_client(db_url) as c2:
        emps = c2.get("/api/employees?search=QA Test Manager").json()
        assert len(emps) == 1
        assert emps[0]["employee_code"] == "EMP-QA1"

        brands = c2.get("/api/brands").json()
        assert any(b["name"] == "QABrand" for b in brands)

        rosters = c2.get("/api/rosters").json()
        assert len(rosters) == 1
        r_detail = c2.get(f"/api/rosters/{rosters[0]['id']}").json()
        edited = [e for e in r_detail["entries"] if e["id"] == qa_work_entry["id"]]
        assert len(edited) == 1
        assert edited[0]["is_manually_edited"] is True
        assert edited[0]["notes"] == "QA verified"
    app.dependency_overrides.clear()


def test_roster_publish_succeeds_when_valid_and_persists(tmp_path):
    db_path = tmp_path / "qa_publish.db"
    db_url = f"sqlite:///{db_path}"
    engine = create_engine(db_url, connect_args={"check_same_thread": False})
    TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
    Base.metadata.create_all(bind=engine)

    def override_get_db():
        s = TestingSessionLocal()
        try:
            yield s
        finally:
            s.close()

    app.dependency_overrides[get_db] = override_get_db
    try:
        with TestClient(app) as c:
            # Create minimal valid org: 1 pod, 1 employee, 1 brand, 1 process, 1 rule, 1 assignment
            pod_id = c.post("/api/pods", json={"name": "Clean Pod"}).json()["id"]
            emp_id = c.post(
                "/api/employees",
                json={
                    "employee_code": "EMP-PUB",
                    "full_name": "Publish Ready",
                    "email": "pub@rosteriq.io",
                    "designation": "CX Lead",
                    "pod_id": pod_id,
                    "joining_date": "2026-01-01",
                    "max_working_days_per_week": 6,
                    "preferred_weekly_off": "SUNDAY",
                },
            ).json()["id"]
            brand_id = c.post("/api/brands", json={"name": "CleanBrand"}).json()["id"]
            proc_id = c.post("/api/processes", json={"name": "Support", "code": "SUP"}).json()["id"]
            c.post(
                "/api/operating-rules",
                json={
                    "brand_id": brand_id,
                    "process_id": proc_id,
                    "operating_type": "WEEKDAYS_ONLY",
                    "sunday_working": False,
                    "public_holiday_working": False,
                    "min_staff_required": 1,
                    "effective_from": "2026-01-01",
                },
            )
            c.post(
                "/api/assignments",
                json={
                    "employee_id": emp_id,
                    "brand_id": brand_id,
                    "process_id": proc_id,
                    "start_date": "2026-01-01",
                    "assignment_type": "PRIMARY",
                },
            )
            gen = c.post("/api/rosters/generate", json={"month": 12, "year": 2026})
            assert gen.status_code == 201
            roster_id = gen.json()["id"]

            val = c.post(f"/api/rosters/{roster_id}/validate")
            assert val.status_code == 200
            assert val.json()["is_valid"] is True

            pub = c.post(f"/api/rosters/{roster_id}/publish")
            assert pub.status_code == 200
            assert pub.json()["status"] == "PUBLISHED"

        # New client session (simulating refresh/restart)
        with TestClient(app) as c2:
            rosters = c2.get("/api/rosters").json()
            assert rosters[0]["status"] == "PUBLISHED"
    finally:
        app.dependency_overrides.clear()
