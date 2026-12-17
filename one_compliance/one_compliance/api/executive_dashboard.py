import calendar
import frappe
from frappe import _
from frappe.utils import (
    getdate,
    flt,
    add_days,
    today,
)
from hrms.hr.doctype.employee_checkin.employee_checkin import (
    calculate_working_hours,
    add_log_based_on_employee_field,
)
# ============================================================
# EMPLOYEE HELPERS
# ============================================================
def get_logged_in_employee():
    """
    Return the Employee linked to the currently logged-in user.
    """
    user = frappe.session.user
    if not user or user == "Guest":
        return None
    return frappe.db.get_value(
        "Employee",
        {"user_id": user},
        "name",
    )
def get_employee_details(employee):
    """
    Return basic employee information.
    """
    if not employee:
        return {}
    employee_data = frappe.db.get_value(
        "Employee",
        employee,
        [
            "name",
            "employee_name",
            "department",
            "designation",
            "image",
        ],
        as_dict=True,
    )
    if not employee_data:
        return {}
    return {
        "employee_id": employee_data.name,
        "employee_name": employee_data.employee_name,
        "department": employee_data.department,
        "designation": employee_data.designation,
        "avatar": employee_data.image,
    }

def get_weekly_target_hours():
    """
    Return the fixed weekly target configured in Compliance Settings.
    The target is shared by Check In / Out, Timesheet, and Effective Hours.
    A default of 45 hours preserves the existing Timesheet/attendance target
    when the setting has not yet been configured.
    """
    weekly_target = frappe.db.get_single_value(
        "Compliance Settings",
        "weekly_target_hours",
    )
    weekly_target = flt(weekly_target)
    if weekly_target <= 0:
        weekly_target = 45
    return weekly_target
# ============================================================
# WORKING HOURS
# ============================================================
def get_working_hours(logs):
    """
    Calculate working hours from Employee Checkin
    IN / OUT records.
    """
    if not logs:
        return 0
    try:
        total_hours = calculate_working_hours(
            logs,
            "Alternating entries as IN and OUT during the same shift",
            "Every Valid Check-in and Check-out",
        )[0]
        return flt(
            total_hours,
            2,
        )
    except Exception:
        frappe.log_error(
            frappe.get_traceback(),
            "Executive Dashboard - Working Hours",
        )
        return 0
# ============================================================
# CHECK-IN DATA
# ============================================================
def get_checkin_data(employee, date):
    """
    Return the first IN and last OUT Employee Checkin
    times for the given date.
    """
    logs = frappe.db.get_all(
        "Employee Checkin",
        filters={
            "employee": employee,
            "time": [
                "between",
                [
                    f"{date} 00:00:00",
                    f"{date} 23:59:59",
                ],
            ],
        },
        fields=[
            "log_type",
            "time",
        ],
        order_by="time asc",
    )
    check_in = None
    check_out = None
    for log in logs:
        if (
            log.log_type == "IN"
            and not check_in
        ):
            check_in = log.time
        elif log.log_type == "OUT":
            check_out = log.time
    return {
        "check_in": check_in,
        "check_out": check_out,
    }
def get_latest_checkin_log(employee):
    """
    Return the latest Employee Checkin record for an employee.
    """
    if not employee:
        return None
    logs = frappe.get_all(
        "Employee Checkin",
        filters={
            "employee": employee,
        },
        fields=[
            "name",
            "log_type",
            "time",
        ],
        order_by="time desc",
        page_length=1,
    )
    return logs[0] if logs else None
# ============================================================
# EMPLOYEE CHECK-IN / CHECK-OUT
# ============================================================
@frappe.whitelist(methods=["POST"])
def record_attendance(log_type):
    """
    Record Check In or Check Out for the logged-in employee.
    Uses HRMS standard Employee Checkin creation and validation.
    """
    # Only accept valid attendance actions.
    log_type = (log_type or "").strip().upper()
    if log_type not in ("IN", "OUT"):
        frappe.throw("Invalid attendance action.")
    # Identify the employee from the logged-in session.
    employee = get_logged_in_employee()
    if not employee:
        frappe.throw(
            "No Employee record is linked to your user account."
        )
    # Find the latest attendance record.
    latest_log = get_latest_checkin_log(employee)
    # Prevent duplicate consecutive actions.
    if log_type == "IN":
        if latest_log and latest_log.log_type == "IN":
            frappe.throw(
                "You are already checked in. Please check out first."
            )
    elif log_type == "OUT":
        if not latest_log or latest_log.log_type != "IN":
            frappe.throw(
                "You are not currently checked in."
            )
    # Create the actual Employee Checkin through HRMS.
    checkin = add_log_based_on_employee_field(
        employee_field_value=employee,
        employee_fieldname="name",
        timestamp=frappe.utils.now_datetime(),
        log_type=log_type,
    )
    return {
        "success": True,
        "message": (
            "Check In recorded successfully."
            if log_type == "IN"
            else "Check Out recorded successfully."
        ),
        "employee": employee,
        "log_name": checkin.name,
        "log_type": checkin.log_type,
        "time": checkin.time,
    }
# ============================================================
# 1. MY DAY SUMMARY
# ============================================================
@frappe.whitelist()
def get_my_day_summary(date=None):
    """
    Return My Day Summary for the logged-in employee.
    Includes:
    - Employee details
    - Check-in
    - Check-out
    - Current check-in state
    """
    employee = get_logged_in_employee()
    if not employee:
        return {
            "error": "Employee not found for current user",
        }
    employee_details = get_employee_details(
        employee
    )
    date = (
        getdate(date)
        if date
        else getdate()
    )
    checkin_data = get_checkin_data(
        employee,
        date,
    )
    latest_log = get_latest_checkin_log(employee)
    is_checked_in = bool(
        latest_log and latest_log.log_type == "IN"
    )
    return {
        "employee": employee,
        "employee_details": employee_details,
        "date": str(date),
        "check_in": checkin_data.get(
            "check_in"
        ),
        "check_out": checkin_data.get(
            "check_out"
        ),
        "is_checked_in": is_checked_in,
    }
# ============================================================
# 2. WEEKLY WORKING HOURS ANALYSIS
# ============================================================
@frappe.whitelist()
def get_weekly_working_hours_analysis():
    """
    Return the logged-in employee's accumulated hours for the current week.
    Tracking always starts on Monday and includes elapsed days through today.
    The same fixed Compliance Settings weekly target is used for all three
    categories: Employee Check In / Out, Timesheet, and Effective Hours.

    The whole week is fetched with two queries (Checkins and Timesheet
    Details) and grouped by day in Python.

    Timesheet Detail.hours is stored in hours.
    Timesheet Detail.lag_time is a Duration stored in seconds.
    Effective hours = Timesheet hours - lag time.
    """
    employee = get_logged_in_employee()
    if not employee:
        return {
            "error": "Employee not found for current user",
            "daily": [],
        }

    today = getdate()
    week_start = add_days(today, -today.weekday())
    week_end_exclusive = add_days(today, 1)
    weekly_target_hours = get_weekly_target_hours()

    # --------------------------------------------------------
    # CHECKIN LOGS FOR THE WEEK, GROUPED BY DAY
    # --------------------------------------------------------
    checkin_logs = frappe.db.get_all(
        "Employee Checkin",
        filters={
            "employee": employee,
            "time": [
                "between",
                [
                    f"{week_start} 00:00:00",
                    f"{today} 23:59:59",
                ],
            ],
        },
        fields=[
            "log_type",
            "time",
        ],
        order_by="time asc",
    )
    logs_by_day = {}
    for log in checkin_logs:
        logs_by_day.setdefault(getdate(log.time), []).append(log)

    # --------------------------------------------------------
    # SUBMITTED TIMESHEET HOURS FOR THE WEEK, GROUPED BY DAY
    # --------------------------------------------------------
    timesheet_rows = frappe.db.sql(
        """
        SELECT
            DATE(tsd.from_time) AS log_date,
            COALESCE(SUM(tsd.hours), 0) AS timesheet_hours,
            COALESCE(SUM(tsd.lag_time), 0) AS lag_seconds
        FROM `tabTimesheet` ts
        INNER JOIN `tabTimesheet Detail` tsd
            ON tsd.parent = ts.name
        WHERE
            ts.employee = %s
            AND ts.docstatus = 1
            AND tsd.from_time >= %s
            AND tsd.from_time < %s
        GROUP BY DATE(tsd.from_time)
        """,
        (
            employee,
            f"{week_start} 00:00:00",
            f"{week_end_exclusive} 00:00:00",
        ),
        as_dict=True,
    )
    timesheet_by_day = {
        getdate(row.log_date): row
        for row in timesheet_rows
    }

    # --------------------------------------------------------
    # BUILD DAILY ROWS AND TOTALS
    # --------------------------------------------------------
    total_working_hours = 0
    total_effective_hours = 0
    total_timesheet_working_hours = 0
    daily_data = []

    current_date = week_start
    while current_date <= today:
        working_hours = get_working_hours(
            logs_by_day.get(current_date, [])
        )

        timesheet_row = timesheet_by_day.get(current_date)
        timesheet_working_hours = flt(
            timesheet_row.timesheet_hours if timesheet_row else 0
        )
        lag_hours = flt(
            timesheet_row.lag_seconds if timesheet_row else 0
        ) / 3600
        effective_hours = max(0, timesheet_working_hours - lag_hours)

        timesheet_working_hours = flt(timesheet_working_hours, 2)
        effective_hours = flt(effective_hours, 2)

        total_working_hours += working_hours
        total_effective_hours += effective_hours
        total_timesheet_working_hours += timesheet_working_hours

        daily_data.append({
            "date": str(current_date),
            "day": current_date.strftime("%a"),
            "working_hours": flt(working_hours, 2),
            "effective_hours": effective_hours,
            "timesheet_working_hours": timesheet_working_hours,
            "is_today": current_date == today,
        })
        current_date = add_days(current_date, 1)

    return {
        "employee": employee,
        "week_start": str(week_start),
        "week_end": str(today),
        "weekly_target_hours": flt(weekly_target_hours, 2),
        "totals": {
            "working_hours": flt(total_working_hours, 2),
            "effective_hours": flt(total_effective_hours, 2),
            "timesheet_working_hours": flt(total_timesheet_working_hours, 2),
        },
        "daily": daily_data,
    }

# ============================================================
# 3. TASK DATA
# ============================================================
def prepare_task_data(task, today):
    """
    Convert a Task row into dashboard-friendly data.
    """
    status = task.status or ""
    start_date = (
        getdate(task.exp_start_date)
        if task.exp_start_date
        else None
    )
    deadline = (
        getdate(task.exp_end_date)
        if task.exp_end_date
        else None
    )
    is_completed = status == "Completed"
    is_pending = (
        not is_completed
        and status != "Cancelled"
    )
    if (
        is_pending
        and deadline is not None
        and deadline < today
    ):
        deadline_state = "Overdue"
    elif deadline == today:
        deadline_state = "Due Today"
    elif deadline and deadline > today:
        deadline_state = "Upcoming"
    else:
        deadline_state = "No Deadline"
    return {
        "name": task.name,
        "subject": task.subject or task.name,
        "status": status,
        "priority": task.priority or "",
        "start_date": (
            str(start_date)
            if start_date
            else None
        ),
        "deadline": (
            str(deadline)
            if deadline
            else None
        ),
        "deadline_state": deadline_state,
        "project": task.project,
        "project_name": task.project_name,
        "customer": task.customer,
        "customer_name": task.customer_name,
        "compliance_sub_category": task.compliance_sub_category,
        "progress": flt(
            task.progress or 0,
            2,
        ),
        "is_completed": is_completed,
    }

# ============================================================
# 4. PROJECT STATUS CARDS AND WORKSPACE
# ============================================================
def get_assigned_projects(user):
    """
    Return active, non-cancelled Projects containing at least one
    non-template, non-group, non-cancelled Task assigned to the user
    through a Task-linked ToDo or shared with the user via DocShare.

    Progress:
        Completed eligible Tasks / Total eligible Tasks * 100.
    Completed Tasks remain eligible for project assignment detection,
    so projects do not disappear when the employee completes their work.
    """
    projects = frappe.db.sql(
        """
        SELECT
            p.name,
            p.project_name,
            p.customer_name,
            p.expected_end_date,
            p.status,
            COUNT(t.name) AS total_tasks,
            SUM(
                CASE
                    WHEN t.status = 'Completed' THEN 1
                    ELSE 0
                END
            ) AS completed_tasks,
            SUM(
                CASE
                    WHEN t.status IN ('Working', 'Completed') THEN 1
                    ELSE 0
                END
            ) AS working_or_completed_tasks
        FROM `tabProject` p
        LEFT JOIN `tabTask` t
            ON t.project = p.name
            AND IFNULL(t.is_template, 0) = 0
            AND IFNULL(t.is_group, 0) = 0
            AND IFNULL(t.status, '') NOT IN (
                'Template',
                'Cancelled'
            )
        WHERE
            p.is_active = 'Yes'
            AND p.status != 'Cancelled'
            AND EXISTS (
                SELECT 1
                FROM `tabTask` assigned_task
                WHERE assigned_task.project = p.name
                    AND IFNULL(assigned_task.is_template, 0) = 0
                    AND IFNULL(assigned_task.is_group, 0) = 0
                    AND IFNULL(assigned_task.status, '') NOT IN ('Template', 'Cancelled')
                    AND (
                        EXISTS (
                            SELECT 1 FROM `tabToDo` td
                            WHERE td.reference_type = 'Task'
                                AND td.reference_name = assigned_task.name
                                AND td.allocated_to = %s
                                AND IFNULL(td.status, 'Open') != 'Cancelled'
                        )
                        OR EXISTS (
                            SELECT 1 FROM `tabDocShare` ds
                            WHERE ds.share_doctype = 'Task'
                                AND ds.share_name = assigned_task.name
                                AND ds.user = %s
                        )
                    )
            )
        GROUP BY
            p.name,
            p.project_name,
            p.customer_name,
            p.expected_end_date,
            p.status,
            p.modified
        ORDER BY
            p.modified DESC
        """,
        (user, user),
        as_dict=True,
    )
    result = []
    for project in projects:
        total_tasks = int(project.total_tasks or 0)
        completed_tasks = int(project.completed_tasks or 0)
        working_or_completed_tasks = int(
            project.working_or_completed_tasks or 0
        )
        if total_tasks:
            progress = flt(
                (completed_tasks / total_tasks) * 100,
                2,
            )
        else:
            progress = 0
        result.append({
            "name": project.name,
            "project_name": project.project_name,
            "customer_name": project.customer_name,
            "expected_end_date": project.expected_end_date,
            "total_tasks": total_tasks,
            "completed_tasks": completed_tasks,
            "progress": progress,
            "status": project.status,
            "has_working_or_completed_task": bool(
                working_or_completed_tasks
            ),
        })
    return result

@frappe.whitelist()
def get_project_status_cards():
    """
    Return project statistics for the Employee Dashboards.
    Total Projects:
        Projects where is_active = Yes, excluding Cancelled projects.
    Assigned Projects:
        See get_assigned_projects().
    """
    user = frappe.session.user
    if not user or user == "Guest":
        frappe.throw("Please log in to view project information.")
    if not frappe.has_permission("Project", "read"):
        frappe.throw("You do not have permission to view projects.")
    total_projects = frappe.db.count(
        "Project",
        filters={
            "is_active": "Yes",
            "status": ["!=", "Cancelled"],
        },
    )
    projects = get_assigned_projects(user)
    return {
        "total_projects": total_projects,
        "assigned_projects_count": len(projects),
        "projects": projects,
    }
def build_project_workspace(assigned_projects, team_project_names=()):
    """
    Build the Projects + Tasks workspace payload.

    assigned_projects:
        Rows from get_assigned_projects(). Returned as `projects`.
    team_project_names:
        Optional Project names returned as `team_projects`
        (used by the Associate dashboard only).
    """
    my_project_names = [
        project["name"]
        for project in assigned_projects
    ]
    team_project_names = list(team_project_names or [])

    # Fetch the union once. A Project may legitimately appear in
    # both tabs if the user is both assigned to it and its supervisor.
    project_names = list(dict.fromkeys(
        my_project_names + team_project_names
    ))

    if not project_names:
        return {
            "total_projects": 0,
            "projects": [],
            "total_team_projects": 0,
            "team_projects": [],
        }

    # --------------------------------------------------------
    # 2. FETCH PROJECT DETAILS FOR BOTH SETS
    # --------------------------------------------------------
    project_details = frappe.db.get_all(
        "Project",
        filters={
            "name": ["in", project_names],
        },
        fields=[
            "name",
            "project_name",
            "customer",
            "customer_name",
            "expected_end_date",
            "status",
            "is_active",
            "creation",
        ],
    )
    project_details_by_name = {
        project.name: project
        for project in project_details
    }

    # --------------------------------------------------------
    # 3. FETCH ALL ELIGIBLE TASKS FOR THE PROJECT UNION
    # --------------------------------------------------------
    placeholders = ", ".join(
        ["%s"] * len(project_names)
    )
    task_rows = frappe.db.sql(
        f"""
        SELECT
            t.name,
            t.subject,
            t.status,
            t.priority,
            t.exp_start_date,
            t.exp_end_date,
            t.progress,
            t.project,
            t.compliance_sub_category,
            p.project_name,
            p.customer,
            p.customer_name,
            td.allocated_to,
            u.full_name AS assignee_name,
            ds.user AS shared_with,
            shared_user.full_name AS shared_user_name
        FROM `tabTask` t
        INNER JOIN `tabProject` p
            ON p.name = t.project
        LEFT JOIN `tabToDo` td
            ON td.reference_type = 'Task'
            AND td.reference_name = t.name
            AND IFNULL(td.status, 'Open') != 'Cancelled'
        LEFT JOIN `tabUser` u
            ON u.name = td.allocated_to
        LEFT JOIN `tabDocShare` ds
            ON ds.share_doctype = 'Task'
            AND ds.share_name = t.name
        LEFT JOIN `tabUser` shared_user
            ON shared_user.name = ds.user
        WHERE
            t.project IN ({placeholders})
            AND IFNULL(t.is_template, 0) = 0
            AND IFNULL(t.is_group, 0) = 0
            AND IFNULL(t.status, '') NOT IN (
                'Template',
                'Cancelled'
            )
        ORDER BY
            t.project ASC,
            t.exp_end_date ASC,
            t.creation ASC
        """,
        tuple(project_names),
        as_dict=True,
    )

    # --------------------------------------------------------
    # 4. PREPARE TASKS AND COLLECT ASSIGNEES
    # --------------------------------------------------------
    today = getdate()
    task_data_by_name = {}
    tasks_by_project = {
        name: []
        for name in project_names
    }
    project_assignees = {
        name: set()
        for name in project_names
    }

    for row in task_rows:
        # A Task may have multiple ToDo and/or DocShare rows.
        # Prepare and append each Task only once.
        if row.name not in task_data_by_name:
            task_data = prepare_task_data(
                row,
                today,
            )
            task_data["assignees"] = []
            task_data_by_name[row.name] = task_data
            tasks_by_project[row.project].append(task_data)

        # Collect ToDo assignees and users explicitly given
        # access through Frappe's Task Share feature.
        task_assignees = task_data_by_name[row.name]["assignees"]

        if row.allocated_to:
            assignee_name = row.assignee_name or row.allocated_to
            if assignee_name not in task_assignees:
                task_assignees.append(assignee_name)
            project_assignees[row.project].add(assignee_name)

        if row.shared_with:
            shared_user_name = row.shared_user_name or row.shared_with
            if shared_user_name not in task_assignees:
                task_assignees.append(shared_user_name)
            project_assignees[row.project].add(shared_user_name)

    def build_project(project, progress, total_tasks, completed_tasks):
        return {
            "name": project.name,
            "project_name": project.project_name,
            "customer": project.customer,
            "customer_name": project.customer_name,
            "expected_end_date": project.expected_end_date,
            "creation": project.creation,
            "status": project.status,
            "is_active": project.is_active,
            "progress": progress,
            "total_tasks": total_tasks,
            "completed_tasks": completed_tasks,
            "assignees": sorted(project_assignees[project.name]),
            "tasks": tasks_by_project[project.name],
        }

    # --------------------------------------------------------
    # 5. BUILD MY PROJECTS RESPONSE
    # --------------------------------------------------------
    my_projects_result = []

    for summary in assigned_projects:
        project = project_details_by_name.get(summary["name"])
        if not project:
            continue

        my_projects_result.append(build_project(
            project,
            summary.get("progress", 0),
            summary.get("total_tasks", 0),
            summary.get("completed_tasks", 0),
        ))

    # --------------------------------------------------------
    # 6. BUILD TEAM PROJECTS RESPONSE (ASSOCIATE ONLY)
    # --------------------------------------------------------
    team_projects_result = []

    for project_name in team_project_names:
        project = project_details_by_name.get(project_name)
        if not project:
            continue

        project_tasks = tasks_by_project[project_name]
        total_tasks = len(project_tasks)
        completed_tasks = sum(
            1
            for task in project_tasks
            if task["is_completed"]
        )
        progress = (
            flt((completed_tasks / total_tasks) * 100, 2)
            if total_tasks
            else 0
        )

        team_projects_result.append(build_project(
            project,
            progress,
            total_tasks,
            completed_tasks,
        ))

    return {
        "total_projects": len(my_projects_result),
        "projects": my_projects_result,
        "total_team_projects": len(team_projects_result),
        "team_projects": team_projects_result,
    }


@frappe.whitelist()
def get_project_workspace():
    """
    Return the logged-in user's My Projects together with all
    eligible Tasks of each project.
    Used by the Executive and Manager dashboards.
    The Associate dashboard uses
    associate_dashboard.get_associate_project_workspace().
    """
    user = frappe.session.user
    if not user or user == "Guest":
        frappe.throw("Please log in to view project information.")
    if not frappe.has_permission("Project", "read"):
        frappe.throw("You do not have permission to view projects.")

    return build_project_workspace(
        get_assigned_projects(user),
    )

# ============================================================
# MY PERFORMANCE (Executive and Associate status cards)
# ============================================================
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

# ============================================================
# EMPLOYEE NOTIFICATIONS
# ============================================================
@frappe.whitelist()
def get_my_notifications():
    """
    Return Notification Log records belonging to the
    currently logged-in user.
    """
    user = frappe.session.user
    if not user or user == "Guest":
        frappe.throw("Please log in to view notifications.")
    notifications = frappe.get_all(
        "Notification Log",
        filters={
            "for_user": user,
        },
        fields=[
            "name",
            "title",
            "description",
            "read",
            "creation",
            "type",
            "document_type",
            "document_name",
            "source_doctype",
            "link",
        ],
        order_by="creation desc",
        limit_page_length=50,
    )
    return notifications
@frappe.whitelist(methods=["POST"])
def mark_notification_as_read(notification_name):
    """
    Mark a notification as read after verifying ownership.
    """
    user = frappe.session.user
    if not user or user == "Guest":
        frappe.throw("Please log in to update notifications.")
    notification_user = frappe.db.get_value(
        "Notification Log",
        notification_name,
        "for_user",
    )
    if notification_user != user:
        frappe.throw("You are not authorized to update this notification.")
    frappe.db.set_value(
        "Notification Log",
        notification_name,
        "read",
        1,
    )
    return {"success": True}
@frappe.whitelist(methods=["POST"])
def mark_all_notifications_as_read():
    """
    Mark all unread notifications belonging to the
    currently logged-in user as read.
    """
    user = frappe.session.user
    if not user or user == "Guest":
        frappe.throw("Please log in to update notifications.")
    frappe.db.set_value(
        "Notification Log",
        {
            "for_user": user,
            "read": 0,
        },
        "read",
        1,
    )
    return {"success": True}
# ============================================================
# EMPLOYEE TO-DO
# ============================================================
@frappe.whitelist()
def get_my_todos():
    """
    Return open ToDo records assigned to the currently logged-in user.
    Includes Task-linked, Project-linked and other ToDo records.
    Closed/Cancelled ToDos are excluded: the dashboard only lists Pending/Overdue,
    and fetching them used to push newly created ToDos past the page limit.
    """
    user = frappe.session.user
    if not user or user == "Guest":
        frappe.throw("Please log in to view your tasks.")
    todos = frappe.get_all(
        "ToDo",
        filters={
            "allocated_to": user,
            "status": "Open",
        },
        fields=[
            "name",
            "description",
            "date",
            "priority",
            "status",
            "reference_type",
            "reference_name",
            "creation",
        ],
        order_by="creation desc",
        limit_page_length=500,
    )
    return todos
def get_my_todo_document(todo_name):
    """
    Fetch a ToDo only if it belongs to the logged-in user.
    """
    user = frappe.session.user
    if not user or user == "Guest":
        frappe.throw("Please log in to update your tasks.")
    if not todo_name:
        frappe.throw("ToDo name is required.")
    todo = frappe.get_doc("ToDo", todo_name)
    if todo.allocated_to != user:
        frappe.throw("You are not authorized to update this task.")
    return todo
@frappe.whitelist(methods=["POST"])
def update_my_todo_status(todo_name, status):
    """
    Update the status of an employee's own ToDo.
    Supports Open and Closed for the checkbox interaction.
    """
    if status not in ["Open", "Closed"]:
        frappe.throw("Invalid ToDo status.")
    todo = get_my_todo_document(todo_name)
    todo.status = status
    todo.save(ignore_permissions=True)
    return {
        "success": True,
        "status": todo.status,
    }
@frappe.whitelist(methods=["POST"])
def update_my_todo_details(
    todo_name,
    description,
    date,
    priority,
):
    """
    Update the description, deadline and priority
    of an employee's own ToDo.
    """
    todo = get_my_todo_document(todo_name)
    description = (description or "").strip()
    if not description:
        frappe.throw("Task description is required.")
    if not date:
        frappe.throw("Deadline is required.")
    if priority not in ["High", "Medium", "Low"]:
        frappe.throw("Invalid task priority.")
    todo.description = description
    todo.date = frappe.utils.getdate(date)
    todo.priority = priority
    todo.save(ignore_permissions=True)
    return {
        "success": True,
        "name": todo.name,
    }
# ============================================================
# TEAM UPDATES: LEAVE, BIRTHDAYS, ANNIVERSARIES AND EVENTS
# ============================================================
@frappe.whitelist()
def get_team_updates():
    """
    Return current team leave and important dates for the employee's company.
    Important dates include:
    - Employee birthdays
    - Employee work anniversaries
    - Public Frappe Events scheduled in the next 30 days
    Leave details intentionally exclude leave descriptions and leave reasons.
    """
    employee = get_logged_in_employee()
    if not employee:
        return {
            "team_leaves": [],
            "important_dates": [],
        }
    today = getdate()
    end_date = add_days(today, 30)
    company = frappe.db.get_value(
        "Employee",
        employee,
        "company",
    )
    employee_filters = {
        "status": "Active",
    }
    if company:
        employee_filters["company"] = company
    employees = frappe.get_all(
        "Employee",
        filters=employee_filters,
        fields=[
            "name",
            "employee_name",
            "designation",
            "date_of_birth",
            "date_of_joining",
        ],
    )
    employee_map = {
        row.name: row
        for row in employees
    }
    # --------------------------------------------------------
    # 1. EMPLOYEES CURRENTLY ON APPROVED LEAVE
    # --------------------------------------------------------
    leave_filters = {
        "status": "Approved",
        "docstatus": 1,
        "from_date": ["<=", today],
        "to_date": [">=", today],
    }
    if company:
        leave_filters["company"] = company
    leave_applications = frappe.get_all(
        "Leave Application",
        filters=leave_filters,
        fields=[
            "name",
            "employee",
            "employee_name",
            "from_date",
            "to_date",
        ],
        order_by="from_date asc",
    )
    team_leaves = []
    for leave in leave_applications:
        employee_data = employee_map.get(leave.employee)
        # Do not show inactive or out-of-company employees.
        if not employee_data:
            continue
        team_leaves.append({
            "id": leave.name,
            "name": leave.employee_name or employee_data.employee_name,
            "designation": employee_data.designation or "",
            "from": str(leave.from_date),
            "to": str(leave.to_date),
        })
    # --------------------------------------------------------
    # 2. NEXT OCCURRENCE OF BIRTHDAYS AND WORK ANNIVERSARIES
    # --------------------------------------------------------
    def next_annual_occurrence(value):
        if not value:
            return None
        original_date = getdate(value)
        year = today.year
        def build_date(target_year):
            # Handles 29 February birthdays in non-leap years.
            day = min(
                original_date.day,
                calendar.monthrange(target_year, original_date.month)[1],
            )
            return getdate(
                f"{target_year}-{original_date.month:02d}-{day:02d}"
            )
        occurrence = build_date(year)
        if occurrence < today:
            occurrence = build_date(year + 1)
        if occurrence > end_date:
            return None
        return occurrence
    important_dates = []
    for employee_data in employees:
        if employee_data.date_of_birth:
            birthday = next_annual_occurrence(
                employee_data.date_of_birth
            )
            if birthday:
                important_dates.append({
                    "id": f"birthday-{employee_data.name}",
                    "name": employee_data.employee_name,
                    "description": "Birthday",
                    "date": str(birthday),
                    "type": "Birthday",
                    "icon": "lucide-cake",
                })
        if employee_data.date_of_joining:
            joining_date = getdate(
                employee_data.date_of_joining
            )
            if joining_date <= today:
                anniversary = next_annual_occurrence(
                    joining_date
                )
                if anniversary:
                    years = anniversary.year - joining_date.year
                    important_dates.append({
                        "id": f"anniversary-{employee_data.name}",
                        "name": employee_data.employee_name,
                        "description": (
                            f"Work Anniversary · {years} "
                            f"{'year' if years == 1 else 'years'}"
                        ),
                        "date": str(anniversary),
                        "type": "Anniversary",
                        "icon": "lucide-award",
                    })
    # --------------------------------------------------------
    # 3. PUBLIC COMPANY EVENTS IN THE NEXT 30 DAYS
    # --------------------------------------------------------
    event_filters = {
        "event_type": "Public",
        "status": "Open",
        "starts_on": [
            "between",
            [
                f"{today} 00:00:00",
                f"{end_date} 23:59:59",
            ],
        ],
    }
    if company:
        event_filters["company"] = company
    events = frappe.get_all(
        "Event",
        filters=event_filters,
        fields=[
            "name",
            "subject",
            "event_category",
            "starts_on",
        ],
        order_by="starts_on asc",
    )
    for event in events:
        event_date = getdate(event.starts_on)
        important_dates.append({
            "id": f"event-{event.name}",
            "name": event.subject or "Company Event",
            "description": event.event_category or "Company Event",
            "date": str(event_date),
            "type": "Event",
            "icon": "lucide-calendar-days",
        })
    important_dates.sort(
        key=lambda item: (item["date"], item["name"].lower())
    )
    return {
        "team_leaves": team_leaves,
        "important_dates": important_dates,
    }

# ============================================================
# PROJECT BILLING INSTRUCTION (Employee Dashboard)

# ============================================================

BILLING_INSTRUCTION_FIELD = "custom_billing_instruction"


def _check_billing_instruction_access(project: str) -> None:
    if not frappe.db.exists("Project", project):
        frappe.throw(_("Project {0} not found").format(project), frappe.DoesNotExistError)

    if frappe.has_permission("Project", "write", project):
        return

    user = frappe.session.user
    assigned = user in frappe.parse_json(
        frappe.db.get_value("Project", project, "_assign") or "[]"
    )

    supervisor = False
    if frappe.get_meta("Project").has_field("project_supervisor"):
        supervisor = frappe.db.get_value("Project", project, "project_supervisor") == user

    if not (assigned or supervisor):
        frappe.throw(
            _("You are not allowed to change the billing instruction of this project."),
            frappe.PermissionError,
        )


@frappe.whitelist()
def get_billing_instruction(project: str) -> str:
    _check_billing_instruction_access(project)
    return frappe.db.get_value("Project", project, BILLING_INSTRUCTION_FIELD) or ""


@frappe.whitelist(methods=["POST"])
def set_billing_instruction(project: str, instruction: str | None = None) -> str:
    _check_billing_instruction_access(project)

    doc = frappe.get_doc("Project", project)
    doc.set(BILLING_INSTRUCTION_FIELD, (instruction or "").strip())

    # Access checked above; full save keeps validations + version history
    doc.flags.ignore_permissions = True
    doc.save()

    return doc.get(BILLING_INSTRUCTION_FIELD) or ""