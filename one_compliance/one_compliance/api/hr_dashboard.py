from datetime import datetime, timedelta

import frappe
from frappe import _
from frappe.utils import add_days, add_months, date_diff, flt, get_datetime, getdate, today
from hrms.hr.doctype.employee_checkin.employee_checkin import calculate_working_hours

HR_ROLES = {"HR Manager", "HR User", "System Manager"}

DEFAULT_DAILY_TARGET = 8
# Used only for an employee with no Holiday List (own or company's): Monday-Friday.
FALLBACK_WORKING_WEEKDAYS = {0, 1, 2, 3, 4}

WORKING_HOURS_TYPE = "Alternating entries as IN and OUT during the same shift"
WORKING_HOURS_LOGS = "Every Valid Check-in and Check-out"
# An IN and OUT further apart than this is a forgotten check-out, not a shift.
MAX_PUNCH_PAIR_HOURS = 16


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


def _punch_pairs(logs):
    """
    Complete (IN, OUT) pairs from one employee's logs in time order.
    An OUT without an IN, an IN without an OUT, and pairs longer than
    MAX_PUNCH_PAIR_HOURS are left out. Logs without a log type alternate.
    """
    pairs = []
    in_log = None
    for log in logs:
        if log.log_type == "IN" or (not in_log and log.log_type != "OUT"):
            in_log = log
            continue
        if not in_log:
            continue
        if log.time - in_log.time <= timedelta(hours=MAX_PUNCH_PAIR_HOURS):
            pairs.append((in_log, log))
            in_log = None
        else:
            in_log = None if log.log_type == "OUT" else log
    return pairs


def _logs_of_working_days(logs, working_days):
    """
    Logs of the complete punch pairs that belong to a working day. A pair
    belongs to the day its shift started (the check-in's own date when it has
    no shift), so an overnight shift is never split at midnight.
    """
    return [
        log
        for pair in _punch_pairs(logs)
        if getdate(pair[0].shift_start or pair[0].time) in working_days
        for log in pair
    ]


def _late_checkins(checkins):
    """
    IN check-ins that came after shift start + late entry grace period.
    Shift: active Shift Assignment first, then the Employee's default shift.
    Employees without a shift are skipped. Yields (checkin, checkin_datetime).
    """
    shifts = _shift_map(list({c.employee for c in checkins}))
    shift_types = {
        row.name: row
        for row in frappe.get_all(
            "Shift Type",
            filters={"name": ["in", list(set(shifts.values())) or [""]]},
            fields=["name", "start_time", "late_entry_grace_period"],
        )
    }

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
        if checkin_dt > allowed_time:
            yield checkin, checkin_dt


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
    # LATE TODAY: first IN after shift start + grace period
    # --------------------------------------------------------
    in_logs = frappe.get_all(
        "Employee Checkin",
        filters={
            "log_type": "IN",
            "time": ["between", [day_start, day_end]],
        },
        fields=["name", "employee", "employee_name", "time"],
        order_by="time asc",
    )
    first_in = {}
    for log in in_logs:
        first_in.setdefault(log.employee, log)

    late_rows = [
        {
            "name": log.name,
            "employee": log.employee,
            "employee_name": log.employee_name,
            "time": log.time,
        }
        for log, _dt in _late_checkins(list(first_in.values()))
    ]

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
def get_daily_target_hours():
    """Daily working hours target from Compliance Settings (default 8)."""
    value = frappe.db.get_single_value("Compliance Settings", "daily_working_hours_target")
    return flt(value) or DEFAULT_DAILY_TARGET


def get_previous_week():
    """Monday to Sunday of last week. Days off come from the Holiday List, not from here."""
    current = getdate(today())
    week_start = add_days(current, -current.weekday() - 7)
    return week_start, add_days(week_start, 6)


def _holiday_dates(holiday_lists, week_start, week_end):
    """{holiday_list: set of dates} for public holidays and weekly offs in the week."""
    dates = {name: set() for name in holiday_lists}
    if not holiday_lists:
        return dates
    for row in frappe.get_all(
        "Holiday",
        filters={
            "parent": ["in", list(holiday_lists)],
            "parenttype": "Holiday List",
            "holiday_date": ["between", [week_start, week_end]],
        },
        fields=["parent", "holiday_date"],
    ):
        dates[row.parent].add(getdate(row.holiday_date))
    return dates


def _leave_days(employees, week_start, week_end):
    """
    {employee: {date: days}} from approved, submitted Leave Applications
    overlapping the week. A half day counts 0.5.
    """
    result = {}
    for leave in frappe.get_all(
        "Leave Application",
        filters={
            "employee": ["in", employees or [""]],
            "status": "Approved",
            "docstatus": 1,
            "from_date": ["<=", week_end],
            "to_date": [">=", week_start],
        },
        fields=["employee", "from_date", "to_date", "half_day", "half_day_date"],
    ):
        start = max(getdate(leave.from_date), week_start)
        end = min(getdate(leave.to_date), week_end)
        half_day_date = getdate(leave.half_day_date) if leave.half_day_date else None
        days = result.setdefault(leave.employee, {})
        for offset in range(date_diff(end, start) + 1):
            day = add_days(start, offset)
            is_half = leave.half_day and (
                half_day_date == day or (not half_day_date and leave.from_date == leave.to_date)
            )
            days[day] = max(days.get(day, 0), 0.5 if is_half else 1)
    return result


@frappe.whitelist()
def get_previous_week_hours():
    """
    Employees who worked less than their own target last week (Monday-Sunday).

    Target = working days x daily target (Compliance Settings), where working
    days leave out the employee's holidays and weekly offs (their Holiday List,
    else the company's), days before joining, and approved leave (half day =
    half a day). Worked hours come from Employee Checkins on working days
    only; hours on holidays and weekly offs don't count. An overnight shift
    counts in full for the day it started.
    """
    _check_access()

    week_start, week_end = get_previous_week()
    daily_target = get_daily_target_hours()

    employees = frappe.get_all(
        "Employee",
        filters={"status": "Active"},
        fields=["name", "employee_name", "department", "image", "company", "holiday_list", "date_of_joining"],
        order_by="employee_name asc",
    )
    employee_ids = [emp.name for emp in employees]

    company_lists = {
        row.name: row.default_holiday_list
        for row in frappe.get_all("Company", fields=["name", "default_holiday_list"])
    }
    holiday_list_of = {
        emp.name: emp.holiday_list or company_lists.get(emp.company)
        for emp in employees
    }
    holidays = _holiday_dates(
        {name for name in holiday_list_of.values() if name},
        week_start,
        week_end,
    )
    leaves = _leave_days(employee_ids, week_start, week_end)

    # One extra day on each side, so shifts crossing the week's edges keep both punches.
    week_logs = _group_logs_by_employee(frappe.get_all(
        "Employee Checkin",
        filters={
            "employee": ["in", employee_ids or [""]],
            "time": ["between", [
                f"{add_days(week_start, -1)} 00:00:00",
                f"{add_days(week_end, 1)} 23:59:59",
            ]],
        },
        fields=["employee", "log_type", "time", "shift_start"],
        order_by="time asc",
    ))

    week_days = [add_days(week_start, offset) for offset in range(7)]
    summary = {"no_hours": 0, "below_target": 0, "total_short_hours": 0}
    details = []

    for emp in employees:
        holiday_list = holiday_list_of.get(emp.name)
        joined = getdate(emp.date_of_joining) if emp.date_of_joining else None

        if holiday_list:
            off_days = holidays.get(holiday_list, set())
            working = [d for d in week_days if d not in off_days]
        else:
            working = [d for d in week_days if d.weekday() in FALLBACK_WORKING_WEEKDAYS]
        if joined:
            working = [d for d in working if d >= joined]

        employee_leaves = leaves.get(emp.name, {})
        leave_days = sum(employee_leaves.get(d, 0) for d in working)
        target = round((len(working) - leave_days) * daily_target, 2)
        if target <= 0:
            continue

        # Only hours on working days count: work on holidays and weekly offs is ignored.
        try:
            worked = _worked_hours(_logs_of_working_days(week_logs.get(emp.name, []), set(working)))
        except Exception:
            frappe.log_error(
                title=f"HR Dashboard - Pending Hours ({emp.name})",
                message=frappe.get_traceback(),
            )
            continue

        short = round(target - worked, 2)
        if short <= 0:
            continue

        status = "NO_HOURS" if worked <= 0 else "BELOW_TARGET"
        summary["no_hours" if status == "NO_HOURS" else "below_target"] += 1
        summary["total_short_hours"] = round(summary["total_short_hours"] + short, 2)

        details.append({
            "employee": emp.name,
            "employee_name": emp.employee_name,
            "department": emp.department,
            "image": emp.image,
            "working_days": len(working),
            "leave_days": leave_days,
            "target_hours": target,
            "worked_hours": worked,
            "short_hours": short,
            "status": status,
            "no_holiday_list": not holiday_list,
        })

    details.sort(key=lambda row: -row["short_hours"])

    return {
        "week": {"from_date": str(week_start), "to_date": str(week_end)},
        "daily_target": daily_target,
        "summary": summary,
        "details": details,
    }


# ============================================================
# 3. LATE CHECK-INS OF THE MONTH
# ============================================================
def _shift_map(employee_ids):
    """
    Shift Type per employee: active Shift Assignment first, then the
    Employee's default shift.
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
    Defaults to the last month.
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
        fields=["name", "employee", "employee_name", "time"],
        order_by="time asc",
    )

    result = {}
    for checkin, checkin_dt in _late_checkins(checkins):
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