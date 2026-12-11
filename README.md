# RosterIQ – Smart Workforce & Roster Management System

A full-stack, constraint-driven workforce scheduling and operations management platform built for multi-brand D2C customer experience operations.

---

## 1. Project Overview & Problem Statement

Customer experience (CX) operations companies manage multiple D2C brands across specialized processes—such as Customer Support (`CS`), Abandoned Cart Conversion (`ACC`), Retention (`RET`), and Non-Delivery Report (`NDR`) Management—using cross-functional operational pods.

Manually building monthly rosters across 30+ employees, 10+ brands, varied operating calendars (365-day vs. weekdays-only vs. excluding public holidays), weekly-off preferences, planned leaves, and comp-offs is error-prone. **RosterIQ** automates monthly roster generation using **Google OR-Tools CP-SAT**, enforces hard operational constraints, detects coverage gaps, and provides a guided change-management workflow when employee availability changes after publication.

---

## 2. Features

- **Constraint-Based Monthly Roster Engine**: Uses OR-Tools CP-SAT (with deterministic MRV heuristic fallback) to generate optimal monthly schedules.
- **Independent Roster Validator**: Audits every generated or manually edited schedule against 10 conflict types (`COVERAGE_GAP`, `INSUFFICIENT_STAFFING`, `LEAVE_CONFLICT`, `COMP_OFF_CONFLICT`, `DOUBLE_BOOKING`, `WEEKLY_OFF_VIOLATION`, `WORKING_LIMIT_VIOLATION`, `INACTIVE_ENTITY_ASSIGNMENT`, `CLOSED_DAY_SCHEDULED`, `UNAVAILABLE_ASSIGNMENT`).
- **5 Synchronized Roster Views**: Monthly Calendar, Employee-wise Matrix, Brand-wise Coverage, Process-wise Coverage, and Pod-wise Roster.
- **Post-Generation Change Impact Workflow**: Mark an employee unavailable mid-month, preserve unaffected entries, recalculate affected brand-process coverage, rank eligible backup replacements, and revalidate immediately.
- **Full CRUD Management**: Employees (with detail profile & historical preservation), Brands & Operating Rules, Processes, Pods & Pod Leads, Many-to-Many Assignments, Leaves/Comp-Offs, and Public Holidays.
- **Analytics & Exports**: Interactive Recharts visualizations and one-click CSV / Excel (`.xlsx`) exports for monthly rosters, employee schedules, brand rosters, coverage, and conflict reports.
- **Optional AI Explanations**: Deterministic natural-language conflict explanations built-in, optionally enhanced via `OPENAI_API_KEY`.

---

## 3. Technology Stack

- **Frontend**: React 18, TypeScript, Vite, Tailwind CSS, Lucide React, Recharts, React Router
- **Backend**: Python 3.12, FastAPI, Pydantic v2, SQLAlchemy 2.0, Alembic
- **Scheduling Engine**: Google OR-Tools CP-SAT (`ortools`) + deterministic constraint-based heuristic
- **Database**: PostgreSQL 16 (via `docker-compose.yml` or Supabase) with SQLite fallback for zero-config local runs
- **Exports & Testing**: `openpyxl`, `csv`, `pytest`, `httpx`

---

## 4. System Architecture & Folder Structure

```
smart roaster/
├── backend/
│   ├── alembic/                  # Database migrations
│   ├── app/
│   │   ├── api/                  # REST routers (crud, roster_api, analytics_api, export_api)
│   │   ├── models/               # 11 normalized SQLAlchemy ORM models
│   │   ├── schemas/              # Pydantic v2 validation schemas
│   │   ├── services/
│   │   │   ├── scheduling/       # Independent scheduling engine (types, calendar, solver, validator, change_impact, explainer)
│   │   │   └── seed.py           # Realistic 32-employee, 10-brand, 4-pod, 4-process dataset
│   │   ├── config.py
│   │   ├── database.py
│   │   └── main.py
│   └── tests/                    # 12+ automated scheduling & API integration tests
├── frontend/
│   └── src/
│       ├── components/           # Dark slate sidebar, top nav, reusable UI primitives
│       ├── pages/                # 12 functional SaaS pages
│       ├── lib/                  # Typed REST client & utilities
│       └── types/                # TypeScript domain interfaces
└── docker-compose.yml            # PostgreSQL 16 container
```

---

## 5. Database Schema & Entity Relationships

11 normalized relational tables:
- `pods` ↔ `employees` (one-to-many pod membership + `pod_lead_employee_id`)
- `brands` & `processes` (independent entities)
- `employee_assignments` (many-to-many bridge linking `employee_id`, `brand_id`, `process_id` with `PRIMARY`/`SECONDARY`, `start_date`, `end_date`)
- `operating_rules` (per `brand_id` + `process_id`: `ALL_DAYS`, `DAILY_EXCEPT_HOLIDAYS`, `WEEKDAYS_ONLY`, `sunday_working`, `public_holiday_working`, `min_staff_required`, `shift_start_time`, `shift_end_time`)
- `employee_availabilities` (`PLANNED_LEAVE`, `COMP_OFF`, `WEEKLY_OFF`, `UNAVAILABLE`, `AVAILABLE` with `APPROVED`/`PENDING`/`REJECTED`)
- `public_holidays` (`holiday_date`, `applicable_location`)
- `rosters` (`month`, `year`, `status`: `DRAFT`/`VALIDATED`/`APPROVED`/`PUBLISHED`)
- `roster_entries` (`roster_id`, `employee_id`, `date`, `brand_id`, `process_id`, `assignment_status`, `is_manually_edited`)
- `conflicts` (`roster_id`, `date`, `conflict_type`, `severity`, `description`, `suggested_resolution`, `ai_explanation`, `resolution_status`)

---

## 6. Scheduling Algorithm & Constraints

### Hard Constraints
1. No employee is scheduled on approved `PLANNED_LEAVE`, `COMP_OFF`, or `UNAVAILABLE` dates.
2. Maximum one working responsibility per employee per day (prevents double-booking and overlapping shifts).
3. Weekly working days never exceed `employee.max_working_days_per_week`.
4. Employees are only assigned to active `(brand_id, process_id)` pairs they hold an active assignment for.
5. Closed brand/process days (per `operating_type`, `sunday_working`, `public_holiday_working`) are never staffed.
6. Minimum staffing (`min_staff_required`) is enforced via slack variables (`shortage[d, b, p]`); any unmet demand is explicitly surfaced as a `COVERAGE_GAP` or `INSUFFICIENT_STAFFING` conflict.

### Soft Constraints (Optimization Objective)
1. **Minimize staffing shortages** (weight `10,000` — highest priority).
2. **Respect `preferred_weekly_off`** (weight `50`).
3. **Prefer `PRIMARY` over `SECONDARY` assignments** (weight `15`).
4. **Fair workload distribution** (`max_total_days - min_total_days`, weight `5`).

---

## 7. Sample Dataset Assumptions

- **32 Employees** across **4 Operational Pods** (`Alpha CX Pod`, `Beta Growth Pod`, `Gamma Logistics Pod`, `Delta Enterprise Pod`), each with a Pod Lead.
- **10 Brands**: 8 single-dedicated-employee brands (`UrbanCart`, `StyleNest`, `GlowBasket`, `FitFuel`, `HomeAura`, `TrendHive`, `PureGlow`, `DailyEssentials`) and 2 multi-employee high-volume brands (`SmartLiving`, `FreshChoice`).
- **4 Processes**: `CS` (365 days), `ACC` (daily except holidays / weekdays), `RET`, `NDR` (weekdays only).
- **40+ Assignments**, **5 Public Holidays**, and sample planned leaves, comp-offs, and pending requests.

---

## 8. Installation & Local Development

### Prerequisites
- Python 3.12+
- Node.js 20+
- PostgreSQL 16 (optional: `docker compose up -d` or SQLite fallback)

### Backend Setup
```bash
cd backend
python -m venv .venv
.venv\Scripts\activate        # Windows
pip install -r requirements.txt
copy .env.example .env
uvicorn app.main:app --reload --port 8000
```

### Frontend Setup
```bash
cd frontend
npm install
npm run dev
```
Open `http://localhost:5173`.

### Running Tests
```bash
cd backend
.venv\Scripts\pytest -v
```

### Environment Variables (`backend/.env`)
- `DATABASE_URL`: PostgreSQL (`postgresql+psycopg2://postgres:postgres@localhost:5432/rosteriq`) or SQLite (`sqlite:///./rosteriq.db`).
- `CORS_ORIGINS`: Comma-separated allowed origins.
- `OPENAI_API_KEY`: Optional OpenAI key for LLM-enhanced conflict explanations (works 100% offline without it).

---

## How I Approached the Problem

1. **How did you model employees, brands, processes, pods, and their relationships?**
   Employees belong to a `Pod` (with one employee designated as Pod Lead). Brands and Processes are independent entities connected via two distinct bridges: `OperatingRule` (defining *when* and *how many* staff a `(brand, process)` pair needs) and `EmployeeAssignment` (a many-to-many mapping of *which* employees can work on `(brand, process)` with `PRIMARY`/`SECONDARY` priority and effective dates).

2. **How does your system generate a roster and determine whether it satisfies the required constraints?**
   `generate_monthly_roster()` converts database state into pure Python dataclasses (`ScheduleInput`), evaluates operating days per `(brand, process, date)`, and solves a binary integer program in Google OR-Tools CP-SAT. Afterward, an independent `validate_roster()` pass audits every entry against all 10 hard-constraint rules. A roster is only marked `VALIDATED` if zero `CRITICAL` or `HIGH` conflicts exist.

3. **How did you handle the difference between single-resource brands and brands with multiple employees?**
   The model treats both uniformly through `OperatingRule.min_staff_required` and `EmployeeAssignment` eligibility. Single-resource brands have `min_staff_required = 1` and 1 primary employee (optionally with a secondary backup), whereas multi-resource brands like `SmartLiving` and `FreshChoice` have `min_staff_required = 2–3` and a pool of 3–5 assigned employees.

4. **What happens when an employee manages all processes for a brand but is unavailable on a required working day?**
   The solver refuses to violate the hard unavailability constraint and instead sets the `shortage[d, b, p]` slack variable to `1`. The validator immediately emits a `CRITICAL` `COVERAGE_GAP` conflict explaining which brand, process, and date are uncovered. In the post-generation Change Impact workflow, the system identifies affected entries, preserves all unaffected entries, and ranks eligible cross-trained backup employees.

5. **How does your system handle conflicting requirements or insufficient staffing?**
   Because `shortage[d, b, p]` slack variables absorb unmet demand, the solver never silently drops constraints or crashes with an opaque `INFEASIBLE` error—it produces the best feasible partial schedule and explicitly reports every gap or staffing shortfall with severity, root cause, and suggested resolution.

6. **Which parts of the process did you automate, and which did you leave under human control? Why?**
   Constraint satisfaction, operating-day evaluation, workload balancing, validation, and backup candidate ranking are fully automated because they are deterministic and error-prone at scale. Final roster publishing (`DRAFT` → `PUBLISHED`), leave approvals, and replacement approvals during mid-month disruptions remain under human control so operations managers retain accountability for business trade-offs.

7. **If the company doubled its team and brand count, what would you change?**
   I would partition CP-SAT solves by pod or connected brand-employee components (reducing solver variable count), move roster generation to an asynchronous task queue (Celery/ARQ) with progress webhooks, and add PostgreSQL read replicas and composite indexes on `(roster_id, date, brand_id)`.

8. **If you had one additional week, what would you improve first?**
   I would add shift-swapping self-service for employees, multi-shift intra-day splitting (morning/evening shifts per brand-process), and automated Alembic migration CI checks against a live PostgreSQL instance.

