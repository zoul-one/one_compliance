import frappe
from frappe.utils import getdate, today


@frappe.whitelist()
def get_checkout_timesheet_state(date=None):
    """Return the employee's timesheet state for a working day: none / draft / submitted."""
    day = getdate(date or today())
    employee = frappe.db.get_value("Employee", {"user_id": frappe.session.user}, "name")
    if not employee:
        frappe.throw("No Employee linked to this user.")

    timesheets = frappe.get_all(
        "Timesheet",
        filters={
            "employee": employee,
            "docstatus": ["in", [0, 1]],
            "start_date": ["<=", day],
            "end_date": [">=", day],
        },
        fields=["name", "docstatus"],
        order_by="docstatus asc, modified desc",  # draft first
    )

    if not timesheets:
        return {"state": "none"}
    first = timesheets[0]
    return {
        "state": "draft" if first.docstatus == 0 else "submitted",
        "name": first.name,
    }