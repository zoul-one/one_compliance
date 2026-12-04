import frappe
from frappe.utils import getdate, today


@frappe.whitelist()
def get_company_performance(from_date=None, to_date=None):
    """Return company-wide employee performance KPIs for a date range.

    Attendance punctuality comes from submitted HRMS Attendance flags. LOP is
    derived from approved Leave Applications whose Leave Type is marked LWP.
    Task ownership follows Task-linked ToDo. This endpoint intentionally has no
    role restrictions in this initial phase, as requested.
    """
    end_date = getdate(to_date or today())
    if from_date:
        start_date = getdate(from_date)
    else:
        fy_year = end_date.year if end_date.month >= 4 else end_date.year - 1
        start_date = getdate(f"{fy_year}-04-01")
    if start_date > end_date:
        frappe.throw("From Date cannot be later than To Date.")

    employees = frappe.get_all(
        "Employee",
        filters={"status": "Active"},
        fields=["name", "employee_name", "department", "designation", "company"],
        order_by="employee_name asc",
    )
    employee_ids = [row.name for row in employees]
    employee_map = {row.name: row for row in employees}
    if not employee_ids:
        return {"period": {"from_date": str(start_date), "to_date": str(end_date)}, "summary": {}, "employees": []}

    # Submitted Attendance records carry HRMS' evaluated late/early flags.
    attendance_rows = frappe.get_all(
        "Attendance",
        filters={
            "employee": ["in", employee_ids],
            "attendance_date": ["between", [start_date, end_date]],
            "docstatus": 1,
        },
        fields=["employee", "attendance_date", "status", "late_entry", "early_exit"],
    )
    attendance = {emp: {"present": 0, "late": 0, "early": 0, "on_time": 0, "absent": 0} for emp in employee_ids}
    for row in attendance_rows:
        stats = attendance[row.employee]
        status = (row.status or "").strip()
        if status == "Present":
            stats["present"] += 1
            if row.late_entry:
                stats["late"] += 1
            if row.early_exit:
                stats["early"] += 1
            # On-time attendance here means the employee was not flagged late
            # at check-in; early checkout is tracked as a separate KPI.
            if not row.late_entry:
                stats["on_time"] += 1
        elif status == "Absent":
            stats["absent"] += 1

    # Approved LWP applications; total_leave_days respects HRMS half-day logic.
    lwp_rows = frappe.db.sql(
        """
        SELECT
            la.employee,
            SUM(COALESCE(la.total_leave_days, 0)) AS lop_days
        FROM `tabLeave Application` la
        INNER JOIN `tabLeave Type` lt ON lt.name = la.leave_type
        WHERE la.docstatus = 1
        AND la.status = 'Approved'
        AND COALESCE(lt.is_lwp, 0) = 1
        AND la.to_date >= %(from_date)s
        AND la.from_date <= %(to_date)s
        AND la.employee IN %(employees)s
        GROUP BY la.employee
        """,
        {
            "from_date": start_date,
            "to_date": end_date,
            "employees": tuple(employee_ids),
        },
        as_dict=True,
    )
    lop_by_employee = {row.employee: float(row.lop_days or 0) for row in lwp_rows}

    # Assigned tasks are discovered through Task-linked ToDos, matching the
    # existing Executive Dashboard convention.
    user_to_employee = {frappe.db.get_value("Employee", emp, "user_id"): emp for emp in employee_ids}
    user_ids = [user for user in user_to_employee if user]
    task_stats = {emp: {"assigned": 0, "completed": 0, "overdue": 0, "completed_on_time": 0} for emp in employee_ids}
    if user_ids:
        task_rows = frappe.db.sql(
            """
            SELECT DISTINCT td.allocated_to, t.name, t.status, t.exp_end_date
            FROM `tabToDo` td
            INNER JOIN `tabTask` t ON td.reference_type = 'Task' AND td.reference_name = t.name
            WHERE td.allocated_to IN %(users)s
              AND IFNULL(td.status, 'Open') != 'Cancelled'
              AND IFNULL(t.is_template, 0) = 0
              AND IFNULL(t.is_group, 0) = 0
              AND IFNULL(t.status, '') NOT IN ('Template', 'Cancelled')
            """,
            {"users": tuple(user_ids)},
            as_dict=True,
        )
        seen = set()
        for row in task_rows:
            emp = user_to_employee.get(row.allocated_to)
            if not emp:
                continue
            key = (emp, row.name)
            if key in seen:
                continue
            seen.add(key)
            stats = task_stats[emp]
            stats["assigned"] += 1
            deadline = getdate(row.exp_end_date) if row.exp_end_date else None
            if row.status == "Completed":
                stats["completed"] += 1
            elif deadline and deadline < end_date:
                stats["overdue"] += 1

    # Company-wide overdue active projects, counted once per project.
    project_rows = frappe.get_all(
        "Project",
        filters={
            "is_active": "Yes",
            "status": ["not in", ["Completed", "Cancelled"]],
            "expected_end_date": ["<", end_date],
        },
        fields=["name", "project_name", "expected_end_date", "status", "company"],
    )
    overdue_projects = len(project_rows)

    result = []
    for emp in employees:
        a = attendance[emp.name]
        t = task_stats[emp.name]
        result.append({
            "employee": emp.name,
            "employee_name": emp.employee_name or emp.name,
            "department": emp.department,
            "designation": emp.designation,
            "company": emp.company,
            "attendance": {
                **a,
                "lop_days": round(lop_by_employee.get(emp.name, 0), 2),
            },
            "tasks": {
                **t,
                "completion_rate": round((t["completed"] / t["assigned"] * 100), 1) if t["assigned"] else 0,
            },
        })

    totals = {
        "employees": len(result),
        "late_checkins": sum(x["attendance"]["late"] for x in result),
        "early_checkouts": sum(x["attendance"]["early"] for x in result),
        "on_time_days": sum(x["attendance"]["on_time"] for x in result),
        "lop_days": round(sum(x["attendance"]["lop_days"] for x in result), 2),
        "overdue_tasks": sum(x["tasks"]["overdue"] for x in result),
        "overdue_projects": overdue_projects,
    }
    return {
        "period": {"from_date": str(start_date), "to_date": str(end_date)},
        "summary": totals,
        "employees": result,
        "overdue_project_list": [
            {"name": p.name, "project_name": p.project_name, "expected_end_date": str(p.expected_end_date), "status": p.status, "company": p.company}
            for p in project_rows
        ],
    }

@frappe.whitelist()
def get_my_performance(from_date=None, to_date=None):
    """Return performance KPIs for the Employee linked to the logged-in user.

    Attendance is based on submitted HRMS Attendance records. LOP is based on
    approved Leave Applications whose Leave Type is marked LWP. Task ownership
    follows Task-linked ToDos allocated to the logged-in user. Overdue projects
    are limited to overdue active projects linked to those assigned Tasks.

    This endpoint never falls back to company-wide figures when the current
    user has no linked Employee record.
    """
    user = frappe.session.user
    if not user or user == "Guest":
        frappe.throw("Please log in to view your performance.", frappe.PermissionError)

    end_date = getdate(to_date or today())
    if from_date:
        start_date = getdate(from_date)
    else:
        fy_year = end_date.year if end_date.month >= 4 else end_date.year - 1
        start_date = getdate(f"{fy_year}-04-01")

    if start_date > end_date:
        frappe.throw("From Date cannot be later than To Date.")

    employee = frappe.db.get_value(
        "Employee",
        {"user_id": user, "status": "Active"},
        ["name", "employee_name", "department", "designation", "company"],
        as_dict=True,
    )

    if not employee:
        frappe.throw(
            "No active Employee record is linked to your user account. "
            "Please contact your administrator."
        )

    employee_id = employee.name

    # Submitted Attendance records carry HRMS' evaluated late/early flags.
    attendance_rows = frappe.get_all(
        "Attendance",
        filters={
            "employee": employee_id,
            "attendance_date": ["between", [start_date, end_date]],
            "docstatus": 1,
        },
        fields=["attendance_date", "status", "late_entry", "early_exit"],
    )

    attendance = {
        "present": 0,
        "late": 0,
        "early": 0,
        "on_time": 0,
        "absent": 0,
    }

    for row in attendance_rows:
        status = (row.status or "").strip()
        if status == "Present":
            attendance["present"] += 1
            if row.late_entry:
                attendance["late"] += 1
            if row.early_exit:
                attendance["early"] += 1
            # Early checkout is tracked separately from late check-in.
            if not row.late_entry:
                attendance["on_time"] += 1
        elif status == "Absent":
            attendance["absent"] += 1

    # Approved LWP applications; total_leave_days respects HRMS half-day logic.
    lwp_rows = frappe.db.sql(
        """
        SELECT SUM(IFNULL(la.total_leave_days, 0)) AS lop_days
        FROM `tabLeave Application` la
        INNER JOIN `tabLeave Type` lt ON lt.name = la.leave_type
        WHERE la.docstatus = 1
          AND la.status = 'Approved'
          AND IFNULL(lt.is_lwp, 0) = 1
          AND la.to_date >= %s
          AND la.from_date <= %s
          AND la.employee = %s
        """,
        (start_date, end_date, employee_id),
        as_dict=True,
    )
    lop_days = float(lwp_rows[0].lop_days or 0) if lwp_rows else 0

    # Only Task-linked ToDos allocated to the current user establish ownership.
    task_rows = frappe.db.sql(
        """
        SELECT DISTINCT
            t.name,
            t.status,
            t.exp_end_date,
            t.completed_on,
            t.project
        FROM `tabToDo` td
        INNER JOIN `tabTask` t
            ON td.reference_type = 'Task'
            AND td.reference_name = t.name
        WHERE td.allocated_to = %s
          AND IFNULL(td.status, 'Open') != 'Cancelled'
          AND IFNULL(t.is_template, 0) = 0
          AND IFNULL(t.is_group, 0) = 0
          AND IFNULL(t.status, '') NOT IN ('Template', 'Cancelled')
        """,
        (user,),
        as_dict=True,
    )

    task_stats = {
        "assigned": 0,
        "completed": 0,
        "overdue": 0,
        "pending_overdue": 0,
        "completed_on_time": 0,
    }
    assigned_project_ids = set()

    for row in task_rows:
        task_stats["assigned"] += 1
        if row.project:
            assigned_project_ids.add(row.project)

        deadline = getdate(row.exp_end_date) if row.exp_end_date else None
        completed_date = getdate(row.completed_on) if row.completed_on else None

        if row.status == "Completed":
            task_stats["completed"] += 1
            if deadline and completed_date and completed_date <= deadline:
                task_stats["completed_on_time"] += 1

        # Overdue includes late-completed and still-pending tasks.
        if deadline and deadline < end_date:
            if row.status == "Completed":
                if completed_date and completed_date > deadline:
                    task_stats["overdue"] += 1
            else:
                task_stats["overdue"] += 1
                task_stats["pending_overdue"] += 1

    # Only overdue projects linked to this user's assigned Tasks are included.
    project_rows = []
    if assigned_project_ids:
        project_rows = frappe.get_all(
            "Project",
            filters={
                "name": ["in", list(assigned_project_ids)],
                "is_active": "Yes",
                "status": ["not in", ["Completed", "Cancelled"]],
                "expected_end_date": ["<", end_date],
            },
            fields=["name", "project_name", "expected_end_date", "status", "company"],
            order_by="expected_end_date asc",
        )

    employee_result = {
        "employee": employee_id,
        "employee_name": employee.employee_name or employee_id,
        "department": employee.department,
        "designation": employee.designation,
        "company": employee.company,
        "attendance": {
            **attendance,
            "lop_days": round(lop_days, 2),
        },
        "tasks": {
            **task_stats,
            "completion_rate": round(
                task_stats["completed"] / task_stats["assigned"] * 100, 1
            ) if task_stats["assigned"] else 0,
        },
    }

    summary = {
        "employees": 1,
        "late_checkins": attendance["late"],
        "early_checkouts": attendance["early"],
        "on_time_days": attendance["on_time"],
        "lop_days": round(lop_days, 2),
        "overdue_tasks": task_stats["overdue"],
        "pending_overdue_tasks": task_stats["pending_overdue"],
        "overdue_projects": len(project_rows),
    }

    return {
        "period": {
            "from_date": str(start_date),
            "to_date": str(end_date),
        },
        "summary": summary,
        "employees": [employee_result],
        "overdue_project_list": [
            {
                "name": project.name,
                "project_name": project.project_name,
                "expected_end_date": str(project.expected_end_date),
                "status": project.status,
                "company": project.company,
            }
            for project in project_rows
        ],
    }

