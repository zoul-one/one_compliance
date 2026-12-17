import frappe

from one_compliance.one_compliance.api.executive_dashboard import (
    build_project_workspace,
    get_assigned_projects,
)
# ============================================================
# ASSOCIATE PROJECT WORKSPACE (MY PROJECTS + TEAM PROJECTS)
# ============================================================
@frappe.whitelist()
def get_associate_project_workspace():
    """
    Return the logged-in user's My Projects and Team Projects,
    together with all eligible Tasks belonging to each project set.

    My Projects uses the same Task-assignment selection as
    executive_dashboard.get_project_status_cards().

    Team Projects contains active, non-cancelled Projects whose
    project_supervisor is the logged-in User.
    """
    user = frappe.session.user
    if not user or user == "Guest":
        frappe.throw("Please log in to view project information.")
    if not frappe.has_permission("Project", "read"):
        frappe.throw("You do not have permission to view projects.")

    # Team Projects are selected directly through the verified
    # Project.project_supervisor Link field (options: User).
    team_project_names = frappe.db.get_all(
        "Project",
        filters={
            "project_supervisor": user,
            "is_active": "Yes",
            "status": ["!=", "Cancelled"],
        },
        pluck="name",
        order_by="modified desc",
    )

    return build_project_workspace(
        get_assigned_projects(user),
        team_project_names,
    )