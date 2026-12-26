import frappe

WORKSPACES = ["Executive Dashboard", "Employee Management"]

HTML_BLOCKS = [
	"Work Overview",
	"Weekly Working Hours",
	"Assigned Task Details",
	"Capability & Performance",
	"Employee Management",
]


def execute():
	"""Delete the old HTML dashboards, now replaced by the Vue dashboard pages."""
	for name in WORKSPACES:
		if frappe.db.get_value("Workspace", name, "module") == "One Compliance":
			frappe.delete_doc("Workspace", name, force=True)

	for name in HTML_BLOCKS:
		frappe.delete_doc_if_exists("Custom HTML Block", name, force=True)
