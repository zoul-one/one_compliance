from datetime import datetime, timedelta

import frappe
from frappe import _
from frappe.utils import add_days, add_months, get_datetime, getdate, today
from hrms.hr.doctype.employee_checkin.employee_checkin import calculate_working_hours

from one_compliance.one_compliance.api.executive_dashboard import get_weekly_target_hours

HR_ROLES = {"HR Manager", "HR User", "System Manager"}

DAY_MAP = {
    "Monday": 0,
    "Tuesday": 1,
    "Wednesday": 2,
    "Thursday": 3,
    "Friday": 4,
    "Saturday": 5,
    "Sunday": 6,
}

WORKING_HOURS_TYPE = "Alternating entries as IN and OUT during the same shift"
WORKING_HOURS_LOGS = "Every Valid Check-in and Check-out"


# ============================================================
# HELPERS
# ============================================================
def _check_access():
    """Allow only HR users and administrators."""
    if not HR_ROLES.intersection(frappe.get_roles()):
        frappe.throw(_("You are not permitted to view the HR Dashboard."), frappe.PermissionError)


def _day_bounds(date):
    return f"{date} 00:00:00", f"{date} 23:59:59"


def _worked_hours(logs):
    """Worked hours from ordered IN/OUT logs, using HRMS' own calculation."""
    if not logs:
        return 0
    hours = calculate_working_hours(logs, WORKING_HOURS_TYPE, WORKING_HOURS_LOGS)[0]
    return round(hours or 0, 2)


def _group_logs_by_employee(logs):
    grouped = {}
    for log in logs:
        grouped.setdefault(log.employee, []).append(log)
    return grouped


# ============================================================
# 1. MAIN DASHBOARD DATA (cards + tables)
# ============================================================
@frappe.whitelist()
def get_hr_dashboard_data():
    """
    Everything the dashboard shows for today, in one call:
    KPI cards (with the employees behind each card), today's check-ins,
    employees not checked in, and the latest leave, attendance and
    expense requests.
    """
    _check_access()

    date = getdate(today())
    day_start, day_end = _day_bounds(date)

    employees = frappe.get_all(
        "Employee",
        filters={"status": "Active"},
        fields=["name", "employee_name", "department", "designation", "image"],
        order_by="employee_name asc",
    )
    employee_map = {row.name: row for row in employees}
    total_employees = len(employees)

    # --------------------------------------------------------
    # TODAY'S CHECK-INS: one row per employee, latest log first
    # --------------------------------------------------------
    checkins = frappe.get_all(
        "Employee Checkin",
        filters={"time": ["between", [day_start, day_end]]},
        fields=["name", "employee", "employee_name", "time", "device_id", "log_type"],
        order_by="time desc",
    )
    present = {}
    for log in checkins:
        if log.employee in present:
            continue
        present[log.employee] = {
            "name": log.name,
            "employee": log.employee,
            "employee_name": log.employee_name,
            "time": log.time,
            "device_id": log.device_id,
            "log_type": log.log_type,
            "image": (employee_map.get(log.employee) or {}).get("image"),
        }
    present_rows = list(present.values())

    # --------------------------------------------------------
    # ON LEAVE TODAY (approved, submitted)
    # --------------------------------------------------------
    leave_rows = frappe.get_all(
        "Leave Application",
        filters={
            "status": "Approved",
            "docstatus": 1,
            "from_date": ["<=", date],
            "to_date": [">=", date],
        },
        fields=["name", "employee", "employee_name", "leave_type", "from_date", "to_date"],
        order_by="employee_name asc",
    )
    on_leave = {}
    for row in leave_rows:
        on_leave.setdefault(row.employee, row)
    on_leave_rows = list(on_leave.values())

    # --------------------------------------------------------
    # NOT CHECKED IN = active, no check-in today, not on leave
    # --------------------------------------------------------
    absent_rows = [
        {
            "name": emp.name,
            "employee": emp.name,
            "employee_name": emp.employee_name,
            "department": emp.department,
            "designation": emp.designation,
            "image": emp.image,
        }
        for emp in employees
        if emp.name not in present and emp.name not in on_leave
    ]

    # --------------------------------------------------------
    # LATE TODAY: IN logs with a late check-in reason
    # --------------------------------------------------------
    late_logs = frappe.get_all(
        "Employee Checkin",
        filters={
            "log_type": "IN",
            "time": ["between", [day_start, day_end]],
            "reason_for_late_checkin": ["is", "set"],
        },
        fields=["name", "employee", "employee_name", "time", "reason_for_late_checkin"],
        order_by="time asc",
    )
    late = {}
    for log in late_logs:
        late.setdefault(log.employee, {
            "name": log.name,
            "employee": log.employee,
            "employee_name": log.employee_name,
            "time": log.time,
            "reason": log.reason_for_late_checkin,
        })
    late_rows = list(late.values())

    # --------------------------------------------------------
    # REQUEST LISTS (latest first, cancelled skipped)
    # --------------------------------------------------------
    leave_requests = frappe.get_all(
        "Leave Application",
        filters={"docstatus": ["!=", 2]},
        fields=["name", "employee", "employee_name", "leave_type", "from_date", "to_date", "status", "docstatus"],
        order_by="creation desc",
        limit=20,
    )
    attendance_requests = frappe.get_all(
        "Attendance Request",
        filters={"docstatus": ["!=", 2]},
        fields=["name", "employee", "employee_name", "from_date", "to_date", "reason", "explanation"],
        order_by="creation desc",
        limit=20,
    )
    expense_claims = frappe.get_all(
        "Expense Claim",
        filters={"docstatus": ["!=", 2]},
        fields=[
            "name",
            "employee",
            "employee_name",
            "posting_date",
            "total_claimed_amount",
            "total_sanctioned_amount",
            "approval_status",
            "status",
            "currency",
        ],
        order_by="creation desc",
        limit=20,
    )

    return {
        "date": str(date),
        "total_employees": total_employees,
        "kpi": {
            "present": len(present_rows),
            "absent": len(absent_rows),
            "on_leave": len(on_leave_rows),
            "late": len(late_rows),
        },
        "present": present_rows,
        "absent": absent_rows,
        "on_leave": on_leave_rows,
        "late": late_rows,
        "leave_requests": leave_requests,
        "attendance_requests": attendance_requests,
        "expense_claims": expense_claims,
    }


# ============================================================
# 1b. APPROVE / REJECT A LEAVE APPLICATION
# ============================================================
@frappe.whitelist(methods=["POST"])
def set_leave_application_status(leave_application, status):
    """
    Approve or reject an Open draft Leave Application from the dashboard.

    Uses the normal HRMS flow: set the status and submit. Permissions and
    HRMS validations (leave approver, balance, overlaps) still apply, so the
    same rules hold as on the Leave Application form.
    """
    _check_access()

    if status not in ("Approved", "Rejected"):
        frappe.throw(_("Invalid leave status."))

    doc = frappe.get_doc("Leave Application", leave_application)
    if doc.docstatus != 0 or doc.status != "Open":
        frappe.throw(_("Leave Application {0} has already been processed.").format(doc.name))

    doc.status = status
    doc.submit()

    return {"name": doc.name, "status": doc.status}


# ============================================================
# 2. PENDING WORK HOURS OF PREVIOUS WEEK
# ============================================================
def get_week_range(reference_date):
    """
    Start and end of the week from Leave Policy Settings start/end day.
    Falls back to Monday-Friday when the settings are empty.
    """
    start_day = frappe.db.get_single_value("Leave Policy Settings", "start_day")
    end_day = frappe.db.get_single_value("Leave Policy Settings", "end_day")

    start_idx = DAY_MAP.get(start_day, 0)
    end_idx = DAY_MAP.get(end_day, 4)

    reference_date = getdate(reference_date)
    start_date = add_days(reference_date, -((reference_date.weekday() - start_idx) % 7))
    end_date = add_days(start_date, (end_idx - start_idx) % 7)
    return start_date, end_date


def get_previous_week_range():
    """Previous week's start/end and the Saturday right after it."""
    current_start, current_end = get_week_range(getdate())
    previous_start = add_days(current_start, -7)
    previous_end = add_days(current_end, -7)
    saturday = add_days(previous_end, 1)
    return previous_start, previous_end, saturday


@frappe.whitelist()
def get_previous_week_hours():
    """
    Employees who had pending hours last week, and whether the Saturday
    after it covered them: COMPLETED, PARTIAL or NOT_WORKED.
    Same rules as cpas get_saturday_completion_dashboard.

    The weekly target comes from Compliance Settings (weekly_target_hours),
    the same value the employee dashboards use.
    """
    _check_access()

    week_start, week_end, saturday = get_previous_week_range()
    required_hours = get_weekly_target_hours()

    employees = frappe.get_all(
        "Employee",
        filters={"status": "Active"},
        fields=["name", "employee_name", "department", "image"],
        order_by="employee_name asc",
    )

    week_logs = _group_logs_by_employee(frappe.get_all(
        "Employee Checkin",
        filters={"time": ["between", [f"{week_start} 00:00:00", f"{week_end} 23:59:59"]]},
        fields=["employee", "log_type", "time"],
        order_by="time asc",
    ))
    saturday_logs = _group_logs_by_employee(frappe.get_all(
        "Employee Checkin",
        filters={"time": ["between", list(_day_bounds(saturday))]},
        fields=["employee", "log_type", "time"],
        order_by="time asc",
    ))

    summary = {"completed": 0, "partial": 0, "not_worked": 0}
    details = []

    for emp in employees:
        try:
            worked = _worked_hours(week_logs.get(emp.name))
            pending = round(max(required_hours - worked, 0), 2)
            if pending <= 0:
                continue

            saturday_hours = _worked_hours(saturday_logs.get(emp.name))
        except Exception:
            frappe.log_error(frappe.get_traceback(), f"HR Dashboard - Pending Hours ({emp.name})")
            continue

        if saturday_hours >= pending:
            status = "COMPLETED"
            summary["completed"] += 1
        elif saturday_hours > 0:
            status = "PARTIAL"
            summary["partial"] += 1
        else:
            status = "NOT_WORKED"
            summary["not_worked"] += 1

        details.append({
            "employee": emp.name,
            "employee_name": emp.employee_name,
            "department": emp.department,
            "image": emp.image,
            "required_hours": required_hours,
            "worked_hours": worked,
            "pending_hours": pending,
            "saturday_hours": saturday_hours,
            "status": status,
        })

    details.sort(key=lambda row: -row["pending_hours"])

    return {
        "week": {
            "from_date": str(week_start),
            "to_date": str(week_end),
            "saturday": str(saturday),
        },
        "required_hours": required_hours,
        "summary": summary,
        "details": details,
    }


# ============================================================
# 3. LATE CHECK-INS OF THE MONTH
# ============================================================
def _shift_map(employee_ids):
    """
    Shift Type per employee: active Shift Assignment first, then the
    Employee's default shift. Same order as the cpas rule.
    """
    if not employee_ids:
        return {}

    shifts = {
        row.name: row.default_shift
        for row in frappe.get_all(
            "Employee",
            filters={"name": ["in", employee_ids]},
            fields=["name", "default_shift"],
        )
        if row.default_shift
    }
    for row in frappe.get_all(
        "Shift Assignment",
        filters={"employee": ["in", employee_ids], "status": "Active", "docstatus": 1},
        fields=["employee", "shift_type"],
        order_by="start_date asc",
    ):
        shifts[row.employee] = row.shift_type
    return shifts


@frappe.whitelist()
def get_late_checkins_of_month(from_date=None, to_date=None, threshold=3):
    """
    Employees whose late check-ins in the period exceed `threshold`.
    Late = IN after shift start + late entry grace period.
    Defaults to the last month, like the cpas version.
    """
    _check_access()

    if not from_date or not to_date:
        to_date = getdate(today())
        from_date = add_months(to_date, -1)
    threshold = int(threshold or 3)

    checkins = frappe.get_all(
        "Employee Checkin",
        filters={
            "log_type": "IN",
            "time": ["between", [f"{from_date} 00:00:00", f"{to_date} 23:59:59"]],
        },
        fields=["name", "employee", "employee_name", "time", "reason_for_late_checkin"],
        order_by="time asc",
    )

    shifts = _shift_map(list({c.employee for c in checkins}))
    shift_types = {
        row.name: row
        for row in frappe.get_all(
            "Shift Type",
            filters={"name": ["in", list(set(shifts.values())) or [""]]},
            fields=["name", "start_time", "late_entry_grace_period"],
        )
    }

    result = {}
    for checkin in checkins:
        shift = shift_types.get(shifts.get(checkin.employee))
        if not shift or shift.start_time is None:
            continue

        checkin_dt = get_datetime(checkin.time)
        shift_start = datetime.combine(checkin_dt.date(), datetime.min.time()) + shift.start_time
        allowed_time = shift_start + timedelta(
            minutes=shift.late_entry_grace_period or 0,
            seconds=1,
        )
        if checkin_dt <= allowed_time:
            continue

        row = result.setdefault(checkin.employee, {
            "employee": checkin.employee,
            "employee_name": checkin.employee_name,
            "late_count": 0,
            "records": [],
        })
        row["late_count"] += 1
        row["records"].append({
            "checkin_name": checkin.name,
            "date": str(checkin_dt.date()),
            "time": checkin_dt.strftime("%H:%M:%S"),
            "reason": checkin.reason_for_late_checkin or "",
            "late_number": row["late_count"],
            "beyond_threshold": row["late_count"] > threshold,
        })

    employees = sorted(
        (row for row in result.values() if row["late_count"] > threshold),
        key=lambda row: (-row["late_count"], (row["employee_name"] or "").lower()),
    )

    return {
        "from_date": str(from_date),
        "to_date": str(to_date),
        "threshold": threshold,
        "employees": employees,
    }