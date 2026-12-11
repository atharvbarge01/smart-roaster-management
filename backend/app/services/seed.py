from datetime import date, time
from sqlalchemy.orm import Session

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


def seed_database(db: Session) -> dict:
    """Populate realistic initial dataset if database is empty."""
    if db.query(Employee).count() > 0:
        return {"seeded": False, "message": "Database already contains data."}

    # 1. Pods (4 operational pods)
    pods_data = [
        ("Alpha CX Pod", "Handles high-touch D2C fashion and beauty brands"),
        ("Beta Growth Pod", "Specializes in abandoned cart conversion and retention"),
        ("Gamma Logistics Pod", "Focuses on NDR management and order fulfillment support"),
        ("Delta Enterprise Pod", "Manages multi-process high-volume flagship brands"),
    ]
    pods = []
    for name, desc in pods_data:
        pod = Pod(name=name, description=desc)
        db.add(pod)
        pods.append(pod)
    db.flush()

    # 2. Employees (32 realistic employees across 4 pods)
    weekdays = ["SUNDAY", "MONDAY", "TUESDAY", "WEDNESDAY", "THURSDAY", "FRIDAY", "SATURDAY"]
    emp_specs = [
        # Pod 0: Alpha CX Pod (8)
        ("EMP-001", "Aarav Mehta", "Pod Lead", 0, 6, "SUNDAY", "CS,Escalations,VIP Support"),
        ("EMP-002", "Priya Nair", "Senior CX Specialist", 0, 6, "SUNDAY", "CS,ACC,Retention"),
        ("EMP-003", "Rohan Kulkarni", "CX Associate", 0, 6, "MONDAY", "CS,NDR"),
        ("EMP-004", "Sneha Iyer", "CX Associate", 0, 6, "TUESDAY", "CS,ACC"),
        ("EMP-005", "Vikram Joshi", "CX Specialist", 0, 6, "WEDNESDAY", "CS,Retention"),
        ("EMP-006", "Ananya Sharma", "CX Associate", 0, 5, "SUNDAY", "CS,ACC"),
        ("EMP-007", "Karan Verma", "CX Associate", 0, 6, "THURSDAY", "CS,NDR"),
        ("EMP-008", "Meera Krishnan", "CX Specialist", 0, 6, "FRIDAY", "CS,Retention"),
        # Pod 1: Beta Growth Pod (8)
        ("EMP-009", "Siddharth Rao", "Pod Lead", 1, 6, "SUNDAY", "ACC,Retention,Analytics"),
        ("EMP-010", "Divya Menon", "Retention Specialist", 1, 6, "MONDAY", "Retention,CS"),
        ("EMP-011", "Aditya Kapoor", "ACC Specialist", 1, 6, "TUESDAY", "ACC,CS"),
        ("EMP-012", "Pooja Deshmukh", "CX Associate", 1, 6, "WEDNESDAY", "ACC,Retention"),
        ("EMP-013", "Rahul Bansal", "CX Associate", 1, 5, "SATURDAY", "ACC,NDR"),
        ("EMP-014", "Neha Gupta", "Retention Associate", 1, 6, "SUNDAY", "Retention,CS"),
        ("EMP-015", "Arjun Malhotra", "CX Associate", 1, 6, "THURSDAY", "CS,ACC"),
        ("EMP-016", "Kavya Reddy", "CX Specialist", 1, 6, "FRIDAY", "CS,Retention"),
        # Pod 2: Gamma Logistics Pod (8)
        ("EMP-017", "Nikhil Patel", "Pod Lead", 2, 6, "SUNDAY", "NDR,CS,Logistics"),
        ("EMP-018", "Ritu Chatterjee", "NDR Specialist", 2, 6, "MONDAY", "NDR,CS"),
        ("EMP-019", "Manish Tiwari", "NDR Associate", 2, 6, "TUESDAY", "NDR,ACC"),
        ("EMP-020", "Swati Mishra", "CX Associate", 2, 5, "SUNDAY", "CS,NDR"),
        ("EMP-021", "Deepak Choudhary", "NDR Associate", 2, 6, "WEDNESDAY", "NDR,CS"),
        ("EMP-022", "Tanvi Kulkarni", "CX Associate", 2, 6, "THURSDAY", "CS,ACC"),
        ("EMP-023", "Harshvardhan Singh", "CX Specialist", 2, 6, "FRIDAY", "CS,NDR"),
        ("EMP-024", "Ishita Bose", "CX Associate", 2, 6, "SATURDAY", "CS,Retention"),
        # Pod 3: Delta Enterprise Pod (8)
        ("EMP-025", "Varun Khanna", "Pod Lead", 3, 6, "SUNDAY", "CS,ACC,Retention,NDR"),
        ("EMP-026", "Shruti Agarwal", "Senior CX Specialist", 3, 6, "MONDAY", "CS,ACC"),
        ("EMP-027", "Gaurav Saxena", "CX Associate", 3, 6, "TUESDAY", "CS,NDR"),
        ("EMP-028", "Nandini Pillai", "Retention Specialist", 3, 5, "SUNDAY", "Retention,ACC"),
        ("EMP-029", "Pranav Gokhale", "ACC Specialist", 3, 6, "WEDNESDAY", "ACC,CS"),
        ("EMP-030", "Aishwarya Rao", "CX Associate", 3, 6, "THURSDAY", "CS,Retention"),
        ("EMP-031", "Yashwant Sinha", "NDR Specialist", 3, 6, "FRIDAY", "NDR,CS"),
        ("EMP-032", "Bhavna Chauhan", "CX Associate", 3, 6, "SATURDAY", "CS,ACC"),
    ]

    employees: list[Employee] = []
    for idx, (code, name, desig, pod_idx, max_days, pref_off, skills) in enumerate(emp_specs):
        email_slug = name.lower().replace(" ", ".")
        emp = Employee(
            employee_code=code,
            full_name=name,
            email=f"{email_slug}@rosteriq.io",
            phone=f"+91-98765{43210 + idx:05d}",
            designation=desig,
            pod_id=pods[pod_idx].id,
            employment_status="ACTIVE",
            joining_date=date(2025, 1 + (idx % 11), 1 + (idx % 20)),
            max_working_days_per_week=max_days,
            preferred_weekly_off=pref_off,
            skills=skills,
            availability_status="AVAILABLE",
        )
        db.add(emp)
        employees.append(emp)
    db.flush()

    # Assign Pod Leads
    pods[0].pod_lead_employee_id = employees[0].id
    pods[1].pod_lead_employee_id = employees[8].id
    pods[2].pod_lead_employee_id = employees[16].id
    pods[3].pod_lead_employee_id = employees[24].id

    # 3. Processes (4 core processes)
    proc_specs = [
        ("Customer Support", "CS", "Omnichannel inbound customer queries, tickets, and order tracking"),
        ("Abandoned Cart Conversion", "ACC", "Outbound follow-up for incomplete checkouts and cart recovery"),
        ("Retention", "RET", "Proactive win-back, subscription renewals, and VIP care"),
        ("NDR Management", "NDR", "Non-delivery report resolution and courier coordination"),
    ]
    processes: dict[str, Process] = {}
    for name, code, desc in proc_specs:
        p = Process(name=name, code=code, description=desc, active_status=True)
        db.add(p)
        processes[code] = p
    db.flush()

    # 4. Brands (10 brands: 8 single-dedicated-employee brands + 2 multi-employee brands)
    brand_specs = [
        ("UrbanCart", "D2C urban lifestyle & gadgets storefront (Single-resource flagship)"),
        ("StyleNest", "Contemporary apparel and accessories brand"),
        ("GlowBasket", "Clean skincare and personal care brand"),
        ("FitFuel", "Sports nutrition and wellness supplements"),
        ("HomeAura", "Modern home decor and lighting"),
        ("TrendHive", "Fast-fashion accessories & footwear"),
        ("PureGlow", "Organic beauty and ayurvedic care"),
        ("DailyEssentials", "Everyday household staples subscription"),
        ("SmartLiving", "High-volume smart home electronics (Multi-resource)"),
        ("FreshChoice", "High-volume gourmet & fresh grocery D2C (Multi-resource)"),
    ]
    brands: dict[str, Brand] = {}
    for name, desc in brand_specs:
        b = Brand(name=name, description=desc, active_status=True)
        db.add(b)
        brands[name] = b
    db.flush()

    # 5. Operating Rules per brand-process
    # 8 single-resource brands: 1 employee handles their core processes (min_staff=1)
    # 2 multi-resource brands: SmartLiving & FreshChoice require multiple staff across processes
    eff_from = date(2026, 1, 1)
    rules_specs = [
        # Single-resource brands (8)
        ("UrbanCart", "CS", "ALL_DAYS", True, True, 1, 2, time(9, 0), time(18, 0)),
        ("UrbanCart", "ACC", "DAILY_EXCEPT_HOLIDAYS", True, False, 1, 1, time(10, 0), time(19, 0)),
        ("StyleNest", "CS", "ALL_DAYS", True, True, 1, 2, time(9, 0), time(18, 0)),
        ("GlowBasket", "CS", "DAILY_EXCEPT_HOLIDAYS", True, False, 1, 2, time(9, 30), time(18, 30)),
        ("FitFuel", "ACC", "WEEKDAYS_ONLY", False, False, 1, 2, time(10, 0), time(19, 0)),
        ("HomeAura", "CS", "DAILY_EXCEPT_HOLIDAYS", True, False, 1, 2, time(9, 0), time(18, 0)),
        ("TrendHive", "NDR", "WEEKDAYS_ONLY", False, False, 1, 2, time(9, 0), time(18, 0)),
        ("PureGlow", "RET", "WEEKDAYS_ONLY", False, False, 1, 2, time(10, 0), time(19, 0)),
        ("DailyEssentials", "CS", "ALL_DAYS", True, True, 1, 2, time(8, 0), time(17, 0)),
        # Multi-resource brands (2)
        ("SmartLiving", "CS", "ALL_DAYS", True, True, 3, 5, time(9, 0), time(18, 0)),
        ("SmartLiving", "ACC", "DAILY_EXCEPT_HOLIDAYS", True, False, 2, 3, time(10, 0), time(19, 0)),
        ("SmartLiving", "NDR", "WEEKDAYS_ONLY", False, False, 2, 3, time(9, 0), time(18, 0)),
        ("FreshChoice", "CS", "ALL_DAYS", True, True, 3, 5, time(8, 0), time(17, 0)),
        ("FreshChoice", "RET", "DAILY_EXCEPT_HOLIDAYS", True, False, 2, 3, time(10, 0), time(19, 0)),
        ("FreshChoice", "NDR", "WEEKDAYS_ONLY", False, False, 2, 3, time(9, 0), time(18, 0)),
    ]
    for b_name, p_code, op_type, sun, hol, min_s, max_s, s_start, s_end in rules_specs:
        db.add(
            OperatingRule(
                brand_id=brands[b_name].id,
                process_id=processes[p_code].id,
                operating_type=op_type,
                sunday_working=sun,
                public_holiday_working=hol,
                min_staff_required=min_s,
                max_staff_required=max_s,
                shift_start_time=s_start,
                shift_end_time=s_end,
                effective_from=eff_from,
            )
        )

    # 6. Employee Assignments (42+ assignments across 32 employees)
    assign_specs = [
        # 8 single-resource brands (dedicated primary employee each)
        (1, "UrbanCart", "CS", "PRIMARY"),
        (1, "UrbanCart", "ACC", "PRIMARY"),
        (2, "StyleNest", "CS", "PRIMARY"),
        (3, "GlowBasket", "CS", "PRIMARY"),
        (4, "FitFuel", "ACC", "PRIMARY"),
        (5, "HomeAura", "CS", "PRIMARY"),
        (6, "TrendHive", "NDR", "PRIMARY"),
        (7, "PureGlow", "RET", "PRIMARY"),
        (8, "DailyEssentials", "CS", "PRIMARY"),
        # Secondary cross-brand backup coverage (employees working across multiple brands)
        (0, "UrbanCart", "CS", "SECONDARY"),
        (0, "StyleNest", "CS", "SECONDARY"),
        (9, "FitFuel", "ACC", "SECONDARY"),
        (10, "PureGlow", "RET", "SECONDARY"),
        (16, "TrendHive", "NDR", "SECONDARY"),
        # SmartLiving multi-employee assignments (CS, ACC, NDR)
        (11, "SmartLiving", "CS", "PRIMARY"),
        (12, "SmartLiving", "CS", "PRIMARY"),
        (13, "SmartLiving", "CS", "PRIMARY"),
        (14, "SmartLiving", "CS", "PRIMARY"),
        (15, "SmartLiving", "CS", "SECONDARY"),
        (17, "SmartLiving", "ACC", "PRIMARY"),
        (18, "SmartLiving", "ACC", "PRIMARY"),
        (19, "SmartLiving", "ACC", "SECONDARY"),
        (20, "SmartLiving", "NDR", "PRIMARY"),
        (21, "SmartLiving", "NDR", "PRIMARY"),
        (22, "SmartLiving", "NDR", "SECONDARY"),
        # FreshChoice multi-employee assignments (CS, RET, NDR)
        (23, "FreshChoice", "CS", "PRIMARY"),
        (24, "FreshChoice", "CS", "PRIMARY"),
        (25, "FreshChoice", "CS", "PRIMARY"),
        (26, "FreshChoice", "CS", "PRIMARY"),
        (27, "FreshChoice", "CS", "SECONDARY"),
        (28, "FreshChoice", "RET", "PRIMARY"),
        (29, "FreshChoice", "RET", "PRIMARY"),
        (30, "FreshChoice", "RET", "SECONDARY"),
        (31, "FreshChoice", "NDR", "PRIMARY"),
        (20, "FreshChoice", "NDR", "SECONDARY"),
        (21, "FreshChoice", "NDR", "SECONDARY"),
        # Additional cross-brand support
        (15, "GlowBasket", "CS", "SECONDARY"),
        (19, "HomeAura", "CS", "SECONDARY"),
        (27, "DailyEssentials", "CS", "SECONDARY"),
    ]
    for emp_idx, b_name, p_code, a_type in assign_specs:
        db.add(
            EmployeeAssignment(
                employee_id=employees[emp_idx].id,
                brand_id=brands[b_name].id,
                process_id=processes[p_code].id,
                start_date=date(2026, 1, 1),
                assignment_type=a_type,
                active_status=True,
            )
        )

    # 7. Public Holidays
    holidays = [
        ("Christmas Day", date(2026, 12, 25), "ALL", "National public holiday"),
        ("New Year's Day", date(2027, 1, 1), "ALL", "New Year public holiday"),
        ("Republic Day", date(2026, 1, 26), "ALL", "National holiday"),
        ("Independence Day", date(2026, 8, 15), "ALL", "National holiday"),
        ("Gandhi Jayanti", date(2026, 10, 2), "ALL", "National holiday"),
    ]
    for h_name, h_date, loc, desc in holidays:
        db.add(
            PublicHoliday(
                holiday_name=h_name,
                holiday_date=h_date,
                applicable_location=loc,
                description=desc,
            )
        )

    # 8. Sample Employee Availability (Planned Leaves, Comp-Offs, Pending Requests)
    avail_specs = [
        (1, date(2026, 12, 14), "PLANNED_LEAVE", "Family function", "APPROVED"),
        (2, date(2026, 12, 18), "COMP_OFF", "Worked extra shift during sale weekend", "APPROVED"),
        (11, date(2026, 12, 12), "PLANNED_LEAVE", "Personal leave", "APPROVED"),
        (12, date(2026, 12, 12), "COMP_OFF", "Cyber Monday comp-off", "APPROVED"),
        (17, date(2026, 12, 21), "PLANNED_LEAVE", "Medical appointment", "APPROVED"),
        (23, date(2026, 12, 16), "PLANNED_LEAVE", "Out of town", "APPROVED"),
        (24, date(2026, 12, 16), "PLANNED_LEAVE", "Annual leave", "APPROVED"),
        (28, date(2026, 12, 22), "UNAVAILABLE", "Training workshop", "APPROVED"),
        (14, date(2026, 12, 24), "PLANNED_LEAVE", "Holiday travel", "PENDING"),
    ]
    for emp_idx, a_date, a_type, reason, status in avail_specs:
        db.add(
            EmployeeAvailability(
                employee_id=employees[emp_idx].id,
                date=a_date,
                availability_type=a_type,
                reason=reason,
                approval_status=status,
            )
        )

    db.commit()
    return {
        "seeded": True,
        "pods": len(pods),
        "employees": len(employees),
        "brands": len(brands),
        "processes": len(processes),
        "assignments": len(assign_specs),
    }

