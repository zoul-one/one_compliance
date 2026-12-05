# Copyright (c) 2026, Zoul Technologies Private Limited and contributors
# For license information, please see license.txt

"""Data for the Compliance Desk Dashboard (Vue island).

Mirrors the One Compliance workspace: the same shortcuts, grouped into
sections, each with a live count. Every count goes through `frappe.get_list`,
so it honours the user's permissions, and anything the user cannot read is
left out instead of showing a number they are not allowed to see.
"""

import frappe
from frappe import _
from frappe.desk.reportview import execute
from frappe.query_builder.functions import Count
from frappe.utils import add_days, cint, date_diff, getdate, today

OPEN_PROJECT_STATUSES = ["Open", "Overdue"]
OPEN_TASK_STATUSES = ["Open", "Working", "Pending Review", "Overdue"]

# `_assign` holds a JSON list of users, e.g. ["a@x.com"]. NULL, "" and "[]" all
# mean nobody is assigned; none of them contains a double quote. Frappe wraps
# "not like" in ifnull(..., ""), so this one filter catches all three, and it
# works as a list-view route option too.
UNASSIGNED_FILTER = ["not like", '%"%']

# A project counts as stalled when neither it nor any of its tasks changed in
# this many days.
STALLED_AFTER_DAYS = 14
RENEWAL_WINDOW_DAYS = 60
RISK_WINDOW_DAYS = 30
MISSING_PROJECT_WINDOW_DAYS = 30

# Compliance Agreement workflow stages a manager acts on. A stage is shown only
# if the live workflow has it and the user's roles can move it on, except
# `info` stages (waiting on someone else), which are shown to anyone who can read.
APPROVAL_STAGES = [
	{"doctype": "Compliance Agreement", "state": "Pending", "label": "Agreements to approve"},
	{"doctype": "Compliance Agreement", "state": "Draft", "label": "Agreements to send for review"},
	{"doctype": "Compliance Agreement", "state": "Approved", "label": "Approved, not sent to customer"},
	{
		"doctype": "Compliance Agreement",
		"state": "Customer Approval Waiting",
		"label": "Waiting on customer",
		"info": True,
	},
	{"doctype": "Sales Order", "state": "Pending", "label": "Sales Orders not started"},
]

# Workspace shortcuts, grouped. `count_filters` decides what the number on a
# DocType card means. `route_options` are applied to the list view on click so
# the list shows the same records the number counts.
SECTIONS = [
	{
		"key": "sales",
		"label": "Sales & Customers",
		"description": "From first lead to signed agreement and order",
		"items": [
			{
				"label": "Lead",
				"type": "DocType",
				"link_to": "Lead",
				"count_label": "Open",
				"count_filters": [["status", "not in", ["Converted", "Do Not Contact"]]],
			},
			{
				"label": "Opportunity",
				"type": "DocType",
				"link_to": "Opportunity",
				"count_label": "Open",
				"count_filters": {"status": "Open"},
			},
			{
				"label": "Customer",
				"type": "DocType",
				"link_to": "Customer",
				"count_label": "Active",
				"count_filters": {"disabled": 0},
			},
			{
				"label": "Compliance Agreement",
				"type": "DocType",
				"link_to": "Compliance Agreement",
				"count_label": "Active",
				"count_filters": {"status": "Active"},
			},
			{
				"label": "Sales Order",
				"type": "DocType",
				"link_to": "Sales Order",
				# One Compliance Sales Order workflow states, not ERPNext's status.
				"count_filters": {"workflow_state": ["in", ["In Progress", "Proforma Invoice"]]},
				"breakdown": [
					{"label": "In Progress", "filters": {"workflow_state": "In Progress"}},
					{"label": "Proforma Invoice", "filters": {"workflow_state": "Proforma Invoice"}},
				],
			},
		],
	},
	{
		"key": "operations",
		"label": "Operations",
		"description": "Day-to-day compliance work and document movement",
		"items": [
			{
				"label": "Project",
				"type": "DocType",
				"link_to": "Project",
				"count_label": "Active",
				"count_filters": {"status": ["in", OPEN_PROJECT_STATUSES]},
				"breakdown": [
					{
						"label": "Client",
						"filters": {"status": ["in", OPEN_PROJECT_STATUSES], "custom_is_internal": 0},
					},
					{
						"label": "Internal",
						"filters": {"status": ["in", OPEN_PROJECT_STATUSES], "custom_is_internal": 1},
					},
				],
			},
			{
				"label": "Inward Register",
				"type": "DocType",
				"link_to": "Inward Register",
				"count_label": "Open",
				"count_filters": {"status": ["in", ["Open", "Partially Returned"]], "docstatus": ["<", 2]},
			},
			{
				"label": "Outward Register",
				"type": "DocType",
				"link_to": "Outward Register",
				"count_label": "Total",
				"count_filters": {"docstatus": ["<", 2]},
			},
			{
				"label": "Digital Signature",
				"type": "DocType",
				"link_to": "Digital Signature",
				"count_label": "Total",
				"count_filters": {},
			},
			{
				"label": "Task Bulk Assignment",
				"type": "DocType",
				"link_to": "Task Bulk Assignment",
			},
		],
	},
	{
		"key": "vault",
		"label": "Customer Vault",
		"description": "Client documents and credentials, kept safe",
		"items": [
			{
				"label": "Customer Document",
				"type": "DocType",
				"link_to": "Customer Document",
				"count_label": "Total",
				"count_filters": {},
			},
			{
				"label": "Customer Credentials",
				"type": "DocType",
				"link_to": "Customer Credentials",
				"count_label": "Total",
				"count_filters": {},
			},
			{
				"label": "DIN KYC",
				"type": "DocType",
				"link_to": "DIN KYC",
				"count_label": "Total",
				"count_filters": {},
			},
			{
				"label": "Credential Type",
				"type": "DocType",
				"link_to": "Credential Type",
				"count_label": "Total",
				"count_filters": {},
			},
		],
	},
	{
		"key": "setup",
		"label": "Compliance Setup",
		"description": "The categories, templates and rules everything runs on",
		"items": [
			{
				"label": "Category Type",
				"type": "DocType",
				"link_to": "Category Type",
				"count_label": "Total",
				"count_filters": {},
			},
			{
				"label": "Compliance Category",
				"type": "DocType",
				"link_to": "Compliance Category",
				"count_label": "Total",
				"count_filters": {},
			},
			{
				"label": "Compliance Sub Category",
				"type": "DocType",
				"link_to": "Compliance Sub Category",
				"count_label": "Total",
				"count_filters": {},
			},
			{
				"label": "Project Template",
				"type": "DocType",
				"link_to": "Project Template",
				"count_label": "Total",
				"count_filters": {},
			},
			{
				"label": "Task Checklist Template",
				"type": "DocType",
				"link_to": "Task Checklist Template",
				"count_label": "Total",
				"count_filters": {},
			},
			{
				"label": "Purpose",
				"type": "DocType",
				"link_to": "Purpose",
				"count_label": "Total",
				"count_filters": {},
			},
			{
				"label": "Compliance Settings",
				"type": "DocType",
				"link_to": "Compliance Settings",
			},
		],
	},
	{
		"key": "tools",
		"label": "Productivity Tools",
		"description": "Assign, track and organise work in bulk",
		"items": [
			{
				"label": "Project Management Tool",
				"type": "Page",
				"link_to": "project-management_tool",
			},
			{
				"label": "Customer Document Tool",
				"type": "Page",
				"link_to": "customer-document-tool",
			},
			{
				"label": "Internal Project Management",
				"type": "DocType",
				"link_to": "Internal Project Management",
				"hint": "Create internal project",
			},
		],
	},
]

REPORTS = [
	"Detailed Project Summary",
	"Missing Project Summary",
	"Detailed Task Summary",
	"Task Summary",
	"Compliance Agreement Summary",
	"Department wise Project and Invoice Summary",
	"Sales Order Receivable",
	"Sales Order Receivable Summary",
	"Sales Order Receivable Aging Summary",
	"Complete Accounts Receivable Report",
	"Employee Checkin Summary",
]


@frappe.whitelist()
def get_compliance_desk_data(
	company=None, department=None, sort_by="expected_end_date", sort_order="asc", project_kind="all"
):
	"""Everything the Compliance Desk Dashboard needs, in one call.

	`company` narrows every doctype that has a company field (Project, Task,
	Compliance Agreement, Sales Order). `department` narrows Project and Task,
	the only ones with a department. Customers, Digital Signatures and DIN KYC
	have neither and stay unfiltered.

	The Upcoming Deadlines sort/kind ride along so a refresh or filter change
	updates the whole page from one response, in one go.
	"""
	ctx = make_scope(company, department)
	return {
		"user": get_user_info(),
		"company": ctx["company"],
		"department": ctx["department"],
		"companies": get_companies(),
		"departments": get_departments(ctx["company"]),
		"kpis": get_kpis(ctx),
		"attention": get_attention(ctx),
		"overdue_by_category": get_overdue_projects_by_category(ctx),
		"upcoming_due": get_upcoming_due_projects(
			sort_by=sort_by,
			sort_order=sort_order,
			project_kind=project_kind,
			company=ctx["company"],
			department=ctx["department"],
		),
		"sections": get_sections(),
		"reports": get_reports(),
	}


def make_scope(company=None, department=None):
	"""Validated company/department. A department outside the company is dropped."""
	if not (company and frappe.db.exists("Company", company)):
		company = None
	if department:
		department_company = frappe.db.get_value("Department", department, "company")
		if department_company is None and not frappe.db.exists("Department", department):
			department = None
		elif company and department_company and department_company != company:
			department = None
	return {"company": company, "department": department or None}


def get_companies():
	if not can_read("Company"):
		return []
	return frappe.get_list("Company", pluck="name", order_by="name asc", limit_page_length=0)


def get_departments(company=None):
	"""Leaf departments, only the selected company's when one is chosen."""
	if not can_read("Department"):
		return []
	filters = {"is_group": 0}
	if company:
		filters["company"] = company
	return frappe.get_list(
		"Department", filters=filters, pluck="name", order_by="name asc", limit_page_length=0
	)


def scope(doctype, filters, ctx):
	"""Add company/department filters where the doctype has those fields."""
	filters = dict(filters)
	if not ctx:
		return filters
	meta = frappe.get_meta(doctype)
	for field in ("company", "department"):
		if ctx.get(field) and meta.has_field(field):
			filters[field] = ctx[field]
	return filters


def get_user_info():
	return {
		"full_name": frappe.utils.get_fullname(frappe.session.user),
		"today": today(),
	}


def kpi_cards():
	"""The headline cards, same meaning as the app's Number Cards. Fresh dicts each call."""
	cards = [
		{
			"key": "customers",
			"label": _("Customers"),
			"doctype": "Customer",
			"filters": {"disabled": 0},
		},
		{
			"key": "agreements",
			"label": _("Active Agreements"),
			"doctype": "Compliance Agreement",
			"filters": {"status": "Active"},
		},
		{
			"key": "projects",
			"label": _("Client Projects"),
			"doctype": "Project",
			"filters": {"status": ["in", OPEN_PROJECT_STATUSES], "custom_is_internal": 0},
		},
		{
			"key": "internal_projects",
			"label": _("Internal Projects"),
			"doctype": "Project",
			"filters": {"status": ["in", OPEN_PROJECT_STATUSES], "custom_is_internal": 1},
		},
		{
			"key": "overdue_projects",
			"label": _("Overdue Projects"),
			"doctype": "Project",
			"filters": {"status": "Overdue"},
			"tone": "danger",
		},
		{
			"key": "open_tasks",
			"label": _("Open Tasks"),
			"doctype": "Task",
			"filters": {"status": "Open"},
		},
		{
			"key": "working_tasks",
			"label": _("Working Tasks"),
			"doctype": "Task",
			"filters": {"status": "Working"},
			"tone": "warning",
		},
		{
			"key": "overdue_tasks",
			"label": _("Overdue Tasks"),
			"doctype": "Task",
			"filters": {"status": "Overdue"},
			"tone": "danger",
		},
		{
			"key": "completed_tasks",
			"label": _("Completed Tasks"),
			"doctype": "Task",
			"filters": {"status": "Completed"},
			"tone": "success",
		},
	]

	if not frappe.get_meta("Project").has_field("custom_is_internal"):
		# Custom field missing: fall back to one "Active Projects" card.
		cards = [c for c in cards if c["key"] != "internal_projects"]
		for c in cards:
			if c["key"] == "projects":
				c["label"] = _("Active Projects")
				c["filters"].pop("custom_is_internal")

	return cards


def get_kpis(ctx=None):
	result = []
	for card in kpi_cards():
		if not can_read(card["doctype"]):
			continue
		card["filters"] = scope(card["doctype"], card["filters"], ctx)
		card["value"] = get_count(card["doctype"], card["filters"])
		result.append(card)
	return result


def get_overdue_projects_by_category(ctx=None):
	"""Overdue projects grouped by Category Type (GST, Income Tax, Audit, ...)."""
	if not can_read("Project") or not frappe.get_meta("Project").has_field("category_type"):
		return []

	rows = frappe.get_list(
		"Project",
		filters=scope("Project", {"status": "Overdue"}, ctx),
		fields=["category_type", {"COUNT": "*", "as": "count"}],
		group_by="category_type",
		order_by="count desc",
	)
	return [{"category_type": row.category_type or "", "count": row.count} for row in rows]


# Sort options for Upcoming Deadlines, like the list view's sort selector.
DEADLINE_SORT_FIELDS = {
	"expected_end_date",
	"percent_complete",
	"project_name",
	"customer",
	"modified",
	"creation",
}


@frappe.whitelist()
def get_upcoming_due_projects(
	sort_by="expected_end_date",
	sort_order="asc",
	project_kind="all",
	limit=8,
	company=None,
	department=None,
):
	"""Active projects that have an end date. Defaults to nearest end date first.

	`project_kind` is "all", "client" or "internal". Returns the first `limit`
	rows plus how many projects there are of each kind, so the panel can say
	how much is behind the short list.
	"""
	if not can_read("Project"):
		return {"projects": [], "counts": {}}

	if sort_by not in DEADLINE_SORT_FIELDS:
		sort_by = "expected_end_date"
	sort_order = "desc" if str(sort_order).lower() == "desc" else "asc"
	limit = min(max(frappe.utils.cint(limit) or 8, 1), 50)

	meta = frappe.get_meta("Project")
	fields = ["name", "project_name", "status", "expected_end_date", "percent_complete", "customer"]
	if meta.has_field("category_type"):
		fields.append("category_type")

	base_filters = scope(
		"Project",
		{"status": ["in", OPEN_PROJECT_STATUSES], "expected_end_date": ["is", "set"]},
		make_scope(company, department),
	)
	filters = dict(base_filters)
	counts = {"all": get_count("Project", base_filters)}
	if meta.has_field("custom_is_internal"):
		fields.append("custom_is_internal")
		counts["client"] = get_count("Project", {**base_filters, "custom_is_internal": 0})
		counts["internal"] = get_count("Project", {**base_filters, "custom_is_internal": 1})
		if project_kind == "client":
			filters["custom_is_internal"] = 0
		elif project_kind == "internal":
			filters["custom_is_internal"] = 1

	projects = frappe.get_list(
		"Project",
		filters=filters,
		fields=fields,
		# Tie-break on end date so equal values still list the most urgent first.
		order_by=f"{sort_by} {sort_order}, expected_end_date asc",
		limit_page_length=limit,
	)

	current = getdate(today())
	for project in projects:
		project["days_left"] = (getdate(project.expected_end_date) - current).days
	return {"projects": projects, "counts": counts}


# ---------------------------------------------------------------------------
# Number card hover insights (loaded on hover, one card at a time)
# ---------------------------------------------------------------------------


@frappe.whitelist()
def get_kpi_insight(key, company=None, department=None):
	"""A small overview for one number card: 3 stats and a short breakdown.

	Uses the card's own filters (and the page's company/department), so the
	insight always explains the number the user is looking at.
	"""
	ctx = make_scope(company, department)
	card = next((c for c in kpi_cards() if c["key"] == key), None)
	if not card or not can_read(card["doctype"]):
		return None

	doctype = card["doctype"]
	base = scope(doctype, card["filters"], ctx)
	builder = {
		"customers": insight_customers,
		"agreements": insight_agreements,
		"projects": insight_projects,
		"internal_projects": insight_projects,
		"overdue_projects": insight_overdue_projects,
		"open_tasks": insight_open_tasks,
		"working_tasks": insight_open_tasks,
		"overdue_tasks": insight_overdue_tasks,
		"completed_tasks": insight_completed_tasks,
	}.get(key)
	if not builder:
		return None

	insight = builder(doctype, base, ctx)
	insight["doctype"] = doctype
	return insight


def stat(label, value, tone=None, filters=None, doc=None, hint=None):
	"""One hover stat. Clicking opens a list (`filters`) or one record (`doc`)."""
	return {
		"label": label,
		"value": value,
		"tone": tone,
		"route_options": to_route_options(filters) if filters is not None else None,
		"doc": doc,
		"hint": hint,
	}


def top_by_field(doctype, filters, field, limit=5, label_map=None):
	"""Largest groups of `field` within `filters`, each clickable."""
	if not frappe.get_meta(doctype).has_field(field) and field not in ("owner",):
		return []
	rows = frappe.get_list(
		doctype,
		filters=filters,
		fields=[field, {"COUNT": "*", "as": "count"}],
		group_by=field,
		order_by="count desc",
		limit_page_length=limit,
	)
	out = []
	for row in rows:
		value = row.get(field)
		label = (label_map or {}).get(value, value) if value else "Not set"
		out.append(
			{
				"label": label,
				"value": row["count"],
				"route_options": to_route_options(
					{**filters, field: value if value else ["is", "not set"]}
				),
			}
		)
	return out


def top_assignees(doctype, filters, limit=5):
	"""People with the most records in `filters`, read from the `_assign` JSON list."""
	from collections import Counter

	counter = Counter()
	unassigned = 0
	for raw in frappe.get_list(doctype, filters=filters, pluck="_assign", limit_page_length=3000):
		users = frappe.parse_json(raw) if raw else []
		if not users:
			unassigned += 1
		counter.update(users)

	rows = [
		{
			"label": frappe.utils.get_fullname(user),
			"value": count,
			"route_options": to_route_options({**filters, "_assign": ["like", f"%{user}%"]}),
		}
		for user, count in counter.most_common(limit)
	]
	return rows, unassigned


def days_since(date_value):
	return max(0, date_diff(today(), date_value)) if date_value else 0


def insight_customers(doctype, base, ctx):
	month_start = frappe.utils.get_first_day(today())
	new_this_month = {**base, "creation": [">=", month_start]}
	with_agreement = set()
	if can_read("Compliance Agreement"):
		with_agreement = set(
			frappe.get_list(
				"Compliance Agreement",
				filters=scope("Compliance Agreement", {"status": "Active"}, ctx),
				pluck="customer",
				limit_page_length=0,
			)
		)
	total = get_count(doctype, base)
	covered_filters = {**base, "name": ["in", sorted(with_agreement)]}
	uncovered_filters = {**base, "name": ["not in", sorted(with_agreement)]} if with_agreement else base
	covered = get_count(doctype, covered_filters) if with_agreement else 0

	# Agreements aren't a Customer field, so these two links filter by customer
	# name. Past ~1000 names that list is too big for the list view's filter
	# (and its URL), so the numbers then stay unlinked.
	linkable = len(with_agreement) <= 1000
	return {
		"stats": [
			stat("New this month", get_count(doctype, new_this_month), filters=new_this_month),
			stat(
				"With active agreement",
				covered,
				"success",
				filters=covered_filters if linkable and covered else None,
			),
			stat(
				"No active agreement",
				total - covered,
				"warning" if total - covered else None,
				filters=uncovered_filters if linkable and total - covered else None,
			),
		],
		# One Compliance hides ERPNext's customer_type and uses its own required
		# "Client Type" (compliance_customer_type); fall back if it isn't there.
		"breakdown": (
			{"title": "By client type", "rows": top_by_field(doctype, base, "compliance_customer_type")}
			if frappe.get_meta(doctype).has_field("compliance_customer_type")
			else {"title": "By customer type", "rows": top_by_field(doctype, base, "customer_type")}
		),
	}


def insight_agreements(doctype, base, ctx):
	current = today()
	month_start = frappe.utils.get_first_day(current)
	new_this_month = {**base, "creation": [">=", month_start]}
	ending = {**base, "valid_upto": ["between", [current, add_days(current, 60)]]}
	approval = scope(doctype, {"workflow_state": ["in", ["Draft", "Pending"]], "docstatus": ["<", 2]}, ctx)

	soonest = frappe.get_list(
		doctype,
		filters=ending,
		fields=["name", "customer", "valid_upto"],
		order_by="valid_upto asc",
		limit_page_length=4,
	)
	return {
		"stats": [
			stat("New this month", get_count(doctype, new_this_month), filters=new_this_month),
			stat("Ending in 60 days", get_count(doctype, ending), "warning", filters=ending),
			stat("Awaiting approval", get_count(doctype, approval), filters=approval),
		],
		"breakdown": {
			"title": "Ending soonest",
			"kind": "list",
			"rows": [
				{
					"label": row.customer or row.name,
					"value": f"in {date_diff(row.valid_upto, current)}d",
					"doc": row.name,
				}
				for row in soonest
			],
		},
	}


def insight_projects(doctype, base, ctx):
	current = today()
	overdue = {**base, "status": "Overdue"}
	due_week = {**base, "expected_end_date": ["between", [current, add_days(current, 7)]]}
	progress = frappe.get_list(
		doctype, filters=base, fields=[{"AVG": "percent_complete", "as": "avg"}], limit_page_length=1
	)
	avg = round(progress[0].avg or 0) if progress else 0
	return {
		"stats": [
			stat("Overdue", get_count(doctype, overdue), "danger", filters=overdue),
			stat("Due this week", get_count(doctype, due_week), "warning", filters=due_week),
			stat(
				"Avg progress",
				f"{avg}%",
				filters={**base, "percent_complete": ["<", avg]} if avg else None,
				hint=f"Opens the projects below {avg}%",
			),
		],
		"breakdown": {"title": "By category", "rows": top_by_field(doctype, base, "category_type")},
	}


def insight_overdue_projects(doctype, base, ctx):
	oldest = frappe.get_list(
		doctype,
		filters={**base, "expected_end_date": ["is", "set"]},
		fields=["name", "project_name", "expected_end_date"],
		order_by="expected_end_date asc",
		limit_page_length=1,
	)
	cutoff = add_days(today(), -30)
	long_overdue = {**base, "expected_end_date": ["<", cutoff]}
	unassigned = {**base, "_assign": UNASSIGNED_FILTER}
	return {
		"stats": [
			stat(
				"Oldest",
				f"{days_since(oldest[0].expected_end_date)}d" if oldest else "—",
				"danger",
				doc=oldest[0].name if oldest else None,
				hint=f"Opens {oldest[0].project_name or oldest[0].name}" if oldest else None,
			),
			stat("Over 30 days", get_count(doctype, long_overdue), "danger", filters=long_overdue),
			stat("Unassigned", get_count(doctype, unassigned), "warning", filters=unassigned),
		],
		"breakdown": {
			"title": "Customers with most overdue",
			"rows": top_by_field(doctype, base, "customer"),
		},
	}


def insight_open_tasks(doctype, base, ctx):
	current = today()
	due_week = {**base, "exp_end_date": ["between", [current, add_days(current, 7)]]}
	past_due = {**base, "exp_end_date": ["<", current]}
	assignees, unassigned = top_assignees(doctype, base)
	return {
		"stats": [
			stat("Due this week", get_count(doctype, due_week), "warning", filters=due_week),
			stat("Past due date", get_count(doctype, past_due), "danger", filters=past_due),
			stat(
				"Unassigned",
				unassigned,
				"warning" if unassigned else None,
				filters={**base, "_assign": UNASSIGNED_FILTER},
			),
		],
		"breakdown": {"title": "By assignee", "rows": assignees},
	}


def insight_overdue_tasks(doctype, base, ctx):
	oldest = frappe.get_list(
		doctype,
		filters={**base, "exp_end_date": ["is", "set"]},
		fields=["name", "subject", "exp_end_date"],
		order_by="exp_end_date asc",
		limit_page_length=1,
	)
	long_overdue = {**base, "exp_end_date": ["<", add_days(today(), -7)]}
	assignees, unassigned = top_assignees(doctype, base)
	return {
		"stats": [
			stat(
				"Oldest",
				f"{days_since(oldest[0].exp_end_date)}d" if oldest else "—",
				"danger",
				doc=oldest[0].name if oldest else None,
				hint=f"Opens {oldest[0].subject or oldest[0].name}" if oldest else None,
			),
			stat("Over 7 days", get_count(doctype, long_overdue), "danger", filters=long_overdue),
			stat(
				"Unassigned",
				unassigned,
				"warning" if unassigned else None,
				filters={**base, "_assign": UNASSIGNED_FILTER},
			),
		],
		"breakdown": {"title": "Most overdue by assignee", "rows": assignees},
	}


def insight_completed_tasks(doctype, base, ctx):
	current = today()
	week_start = frappe.utils.get_first_day_of_week(current)
	last_week_start = add_days(week_start, -7)
	month_start = frappe.utils.get_first_day(current)

	this_week = {**base, "completed_on": [">=", week_start]}
	last_week = {**base, "completed_on": ["between", [last_week_start, add_days(week_start, -1)]]}
	this_month = {**base, "completed_on": [">=", month_start]}

	completers = top_by_field(doctype, this_month, "completed_by")
	for row in completers:
		if row["label"] != "Not set":
			row["label"] = frappe.utils.get_fullname(row["label"])
	return {
		"stats": [
			stat("This week", get_count(doctype, this_week), "success", filters=this_week),
			stat("Last week", get_count(doctype, last_week), filters=last_week),
			stat("This month", get_count(doctype, this_month), filters=this_month),
		],
		"breakdown": {"title": "Top finishers this month", "rows": completers},
	}


# ---------------------------------------------------------------------------
# Needs attention: what a manager has to act on
# ---------------------------------------------------------------------------


def get_attention(ctx=None):
	"""Each feed is None when the user cannot see its data, so the panel hides."""
	return {
		"approvals": get_pending_approvals(ctx),
		"unassigned": get_unassigned_work(ctx),
		"renewals": get_agreement_renewals(ctx),
		"missing_projects": get_missing_projects(ctx),
		"paused": get_paused_work(ctx),
		"risk": get_compliance_risk(),
	}


def get_pending_approvals(ctx=None):
	from frappe.model.workflow import get_workflow_name

	roles = set(frappe.get_roles())
	stages = []
	for stage in APPROVAL_STAGES:
		doctype = stage["doctype"]
		if not can_read(doctype):
			continue
		workflow_name = get_workflow_name(doctype)
		if not workflow_name:
			continue
		workflow = frappe.get_cached_doc("Workflow", workflow_name)
		if stage["state"] not in {s.state for s in workflow.states}:
			continue
		can_act = any(t.state == stage["state"] and t.allowed in roles for t in workflow.transitions)
		if not can_act and not stage.get("info"):
			continue

		filters = scope(doctype, {"workflow_state": stage["state"], "docstatus": ["<", 2]}, ctx)
		count = get_count(doctype, filters)
		if not count:
			continue
		oldest = frappe.get_list(
			doctype, filters=filters, fields=["modified"], order_by="modified asc", limit_page_length=1
		)
		stages.append(
			{
				"label": stage["label"],
				"doctype": doctype,
				"count": count,
				"oldest_days": date_diff(today(), oldest[0].modified) if oldest else 0,
				"info": bool(stage.get("info")),
				"route_options": to_route_options(filters),
			}
		)

	return {"total": sum(s["count"] for s in stages if not s["info"]), "stages": stages}


def get_unassigned_work(ctx=None):
	"""Unassigned tasks and projects, each with its 5 nearest-due rows.

	Tasks come first: they are what people actually work on, so the panel
	opens on them.
	"""
	sources = (
		{
			"doctype": "Task",
			"label": "Tasks",
			"statuses": OPEN_TASK_STATUSES,
			"fields": ["name", "subject", "project", "exp_end_date", "status"],
			"order_by": "exp_end_date asc, creation asc",
		},
		{
			"doctype": "Project",
			"label": "Projects",
			"statuses": OPEN_PROJECT_STATUSES,
			"fields": ["name", "project_name", "customer", "expected_end_date", "status"],
			"order_by": "expected_end_date asc, creation asc",
		},
	)

	parts = []
	for source in sources:
		doctype = source["doctype"]
		if not can_read(doctype):
			continue
		filters = scope(doctype, {"status": ["in", source["statuses"]], "_assign": UNASSIGNED_FILTER}, ctx)
		parts.append(
			{
				"label": source["label"],
				"doctype": doctype,
				"count": get_count(doctype, filters),
				"route_options": to_route_options(filters),
				"rows": frappe.get_list(
					doctype,
					filters=filters,
					fields=source["fields"],
					order_by=source["order_by"],
					limit_page_length=5,
				),
			}
		)
	if not parts:
		return None
	return {"total": sum(p["count"] for p in parts), "parts": parts}


def get_agreement_renewals(ctx=None):
	doctype = "Compliance Agreement"
	if not can_read(doctype):
		return None

	current = today()
	window_end = add_days(current, RENEWAL_WINDOW_DAYS)
	filters = scope(doctype, {"status": "Active", "valid_upto": ["between", [current, window_end]]}, ctx)
	rows = frappe.get_list(
		doctype,
		filters=filters,
		fields=["name", "customer", "valid_upto"],
		order_by="valid_upto asc",
		limit_page_length=5,
	)
	for row in rows:
		row["days_left"] = date_diff(row.valid_upto, current)

	return {
		"total": get_count(doctype, filters),
		"within_30": get_count(
			doctype,
			{**filters, "valid_upto": ["between", [current, add_days(current, 30)]]},
		),
		"window_days": RENEWAL_WINDOW_DAYS,
		"rows": rows,
		"route_options": to_route_options(filters),
	}


def get_missing_projects(ctx=None):
	"""Agreements that should have produced a project in the last 30 days but didn't.

	Reuses the Missing Project Summary report. That report runs raw SQL without
	permission checks, so only users who may open the report get this panel.
	It is also slow (a query per agreement and date), so the result is cached.
	"""
	report_name = "Missing Project Summary"
	if not frappe.db.exists("Report", report_name):
		return None
	if not frappe.get_doc("Report", report_name).is_permitted():
		return None

	to_date = today()
	from_date = add_days(to_date, -MISSING_PROJECT_WINDOW_DAYS)
	cache_key = f"compliance_desk:missing_projects:{to_date}"
	rows = frappe.cache.get_value(cache_key)
	if rows is None:
		from one_compliance.one_compliance.report.missing_project_summary.missing_project_summary import (
			get_missing_projects as run_report,
		)

		rows = run_report({"date_basis": "Expected Start Date", "from": from_date, "to": to_date})
		frappe.cache.set_value(cache_key, rows, expires_in_sec=600)

	company = (ctx or {}).get("company")
	if company and rows:
		# The report has no company filter; keep rows whose agreement is in it.
		agreements = {r["compliance_agreement"] for r in rows}
		in_company = set(
			frappe.get_all(
				"Compliance Agreement",
				filters={"name": ["in", list(agreements)], "company": company},
				pluck="name",
			)
		)
		rows = [r for r in rows if r["compliance_agreement"] in in_company]

	rows = sorted(rows, key=lambda r: getdate(r["expected_start_date"]))
	return {
		"total": len(rows),
		"window_days": MISSING_PROJECT_WINDOW_DAYS,
		"rows": rows[:5],
		"report": report_name,
		"route_options": {"date_basis": "Expected Start Date", "from": from_date, "to": to_date},
	}


def get_stalled_projects(ctx=None):
	if not can_read("Project"):
		return None

	cutoff = add_days(today(), -STALLED_AFTER_DAYS)
	candidates = frappe.get_list(
		"Project",
		filters=scope(
			"Project", {"status": ["in", OPEN_PROJECT_STATUSES], "modified": ["<", cutoff]}, ctx
		),
		fields=["name", "project_name", "customer", "modified", "percent_complete"],
		order_by="modified asc",
		limit_page_length=500,
	)
	if not candidates:
		return {"total": 0, "rows": [], "days": STALLED_AFTER_DAYS, "route_options": {}}

	# Latest task change per project; a recent task update means not stalled.
	last_task_change = {
		row.project: row.last_modified
		for row in frappe.get_all(
			"Task",
			filters={"project": ["in", [p.name for p in candidates]]},
			fields=["project", {"MAX": "modified", "as": "last_modified"}],
			group_by="project",
		)
	}

	stalled = []
	for project in candidates:
		last_activity = max(filter(None, [project.modified, last_task_change.get(project.name)]))
		if getdate(last_activity) < getdate(cutoff):
			project["idle_days"] = date_diff(today(), last_activity)
			stalled.append(project)

	stalled.sort(key=lambda p: p["idle_days"], reverse=True)
	return {
		"total": len(stalled),
		"days": STALLED_AFTER_DAYS,
		"rows": stalled[:5],
		"route_options": {"name": ["in", [p.name for p in stalled]]} if stalled else {},
	}


def get_paused_work(ctx=None):
	"""Work that isn't moving: stalled projects, plus projects and tasks On Hold.

	The stored status value is "Hold"; the UI says "On Hold" (ERPNext wording).
	Holding a project (set_project_status) also holds its unfinished tasks, so
	"Tasks on hold" only counts tasks held on their own; the rest are already
	covered by their project and would otherwise be counted twice.
	"""
	parts = []

	stalled = get_stalled_projects(ctx)
	if stalled is not None:
		parts.append(
			{
				"key": "stalled",
				"label": "Stalled",
				"doctype": "Project",
				"count": stalled["total"],
				"rows": stalled["rows"],
				"route_options": stalled["route_options"],
			}
		)

	held_project_names = []
	if can_read("Project"):
		held_filters = scope("Project", {"status": "Hold"}, ctx)
		# Every held project, regardless of company/department: a task whose
		# project is held anywhere is covered by that project.
		held_project_names = frappe.get_list(
			"Project", filters={"status": "Hold"}, pluck="name", limit_page_length=0
		)
		rows = frappe.get_list(
			"Project",
			filters=held_filters,
			fields=["name", "project_name", "customer", "modified"],
			order_by="modified asc",
			limit_page_length=5,
		)
		add_hold_details("Project", rows)
		parts.append(
			{
				"key": "held_projects",
				"label": "Projects on hold",
				"doctype": "Project",
				"count": get_count("Project", held_filters),
				"rows": rows,
				"route_options": to_route_options(held_filters),
			}
		)

	if can_read("Task"):
		task_filters = {"status": "Hold"}
		if held_project_names:
			task_filters["project"] = ["not in", held_project_names]
		task_filters = scope("Task", task_filters, ctx)
		rows = frappe.get_list(
			"Task",
			filters=task_filters,
			fields=["name", "subject", "project", "modified"],
			order_by="modified asc",
			limit_page_length=5,
		)
		add_hold_details("Task", rows)
		route_filters = task_filters
		if len(held_project_names) > 1000:
			# Too many names for a list-view filter; open all held tasks instead.
			route_filters = {k: v for k, v in task_filters.items() if k != "project"}
		parts.append(
			{
				"key": "held_tasks",
				"label": "Tasks on hold",
				"doctype": "Task",
				"count": get_count("Task", task_filters),
				"rows": rows,
				"route_options": to_route_options(route_filters),
			}
		)

	if not parts:
		return None
	return {"total": sum(p["count"] for p in parts), "stalled_days": STALLED_AFTER_DAYS, "parts": parts}


def add_hold_details(doctype, rows):
	"""When each record went on hold, and why.

	There is no Version history to read: the hold is written with
	frappe.db.set_value (no Version), and Project/Task don't track changes.
	But the Set Project Status dialog makes a comment mandatory for Hold, and
	set_project_status saves it in the same action, so that comment's time is
	the hold date and its text is the reason. Without a comment (e.g. a task
	held on its own) we fall back to the last-modified date, marked approximate.
	"""
	if not rows:
		return
	from frappe.utils import strip_html_tags

	latest = {}
	for comment in frappe.get_all(
		"Comment",
		filters={
			"reference_doctype": doctype,
			"reference_name": ["in", [r.name for r in rows]],
			"comment_type": "Comment",
		},
		fields=["reference_name", "content", "creation"],
		order_by="creation desc",
	):
		latest.setdefault(comment.reference_name, comment)

	for row in rows:
		comment = latest.get(row.name)
		since = comment.creation if comment else row.modified
		row["held_since"] = getdate(since)
		row["held_days"] = date_diff(today(), since)
		row["held_since_exact"] = bool(comment)
		reason = strip_html_tags(comment.content if comment else "").strip()
		row["reason"] = (reason[:90] + "…") if len(reason) > 90 else reason


def get_compliance_risk():
	"""Client DSCs and DIN KYCs that expired in the last 30 days or expire in the next 30."""
	current = today()
	window = ["between", [add_days(current, -RISK_WINDOW_DAYS), add_days(current, RISK_WINDOW_DAYS)]]
	sources = [
		("Digital Signature", "Digital Signatures", ["customer_name"]),
		("DIN KYC", "DIN KYC", ["customer_name", "director_name"]),
	]

	parts, all_rows = [], []
	for doctype, label, title_fields in sources:
		if not can_read(doctype) or not frappe.get_meta(doctype).has_field("expiry_date"):
			continue
		meta = frappe.get_meta(doctype)
		fields = ["name", "expiry_date"] + [f for f in title_fields if meta.has_field(f)]
		filters = {"expiry_date": window}
		rows = frappe.get_list(
			doctype, filters=filters, fields=fields, order_by="expiry_date asc", limit_page_length=5
		)
		for row in rows:
			row["doctype"] = doctype
			row["title"] = " · ".join(filter(None, [row.get(f) for f in title_fields])) or row.name
			row["days_left"] = date_diff(row.expiry_date, current)
		parts.append(
			{
				"label": label,
				"doctype": doctype,
				"count": get_count(doctype, filters),
				"route_options": to_route_options(filters),
				"rows": rows,
			}
		)
		all_rows.extend(rows)

	if not parts:
		return None
	all_rows.sort(key=lambda r: r["days_left"])
	return {
		"total": sum(p["count"] for p in parts),
		"window_days": RISK_WINDOW_DAYS,
		"parts": parts,
		# Mixed view: the 5 most urgent across both.
		"rows": all_rows[:5],
	}


def get_sections():
	sections = []
	for section in SECTIONS:
		items = []
		for item in section["items"]:
			entry = {k: v for k, v in item.items() if k not in ("count_filters", "breakdown")}
			if item["type"] == "DocType":
				if not can_read(item["link_to"]):
					continue
				entry["is_single"] = bool(frappe.get_meta(item["link_to"]).issingle)
				if "count_filters" in item and not entry["is_single"]:
					entry["count"] = get_count(item["link_to"], item["count_filters"])
					entry["route_options"] = to_route_options(item["count_filters"])
					if item.get("breakdown") and all(
						filters_valid(item["link_to"], part["filters"]) for part in item["breakdown"]
					):
						entry["breakdown"] = [
							{
								"label": part["label"],
								"count": get_count(item["link_to"], part["filters"]),
								"route_options": to_route_options(part["filters"]),
							}
							for part in item["breakdown"]
						]
			elif item["type"] == "Page":
				if not can_open_page(item["link_to"]):
					continue
			items.append(entry)

		if items:
			sections.append({**{k: v for k, v in section.items() if k != "items"}, "items": items})
	return sections


def get_reports():
	reports = frappe.get_all(
		"Report",
		filters={"name": ["in", REPORTS], "disabled": 0},
		fields=["name", "ref_doctype", "report_type", "is_standard"],
	)
	allowed = []
	for report in reports:
		if frappe.has_permission("Report", "read", report.name) and (
			not report.ref_doctype or can_read(report.ref_doctype)
		):
			allowed.append(report)

	# Keep the curated order.
	order = {name: i for i, name in enumerate(REPORTS)}
	return sorted(allowed, key=lambda r: order.get(r.name, len(order)))


def get_count(doctype, filters):
	"""Permission-aware count, the same way the list view counts."""
	query = execute(doctype, fields=[f"`tab{doctype}`.name"], filters=filters, order_by=None, run=0)
	return frappe.qb.from_(query).select(Count("*")).run()[0][0]


def filters_valid(doctype, filters):
	"""True if every filtered field exists on the DocType (custom fields may be missing)."""
	from frappe.model import default_fields

	meta = frappe.get_meta(doctype)
	return all(meta.has_field(field) or field in default_fields for field in filters)


def can_read(doctype):
	return bool(frappe.db.exists("DocType", doctype)) and frappe.has_permission(doctype, "read")


def can_open_page(page_name):
	if not frappe.db.exists("Page", page_name):
		return False
	return frappe.get_doc("Page", page_name).is_permitted()


def to_route_options(filters):
	"""Turn query filters into list-view route options.

	The list view only turns a date filter into a date-range picker when the
	operator is spelled "Between" (capital B, see frappe ui/filters/filter.js).
	With "between" it puts "from,to" into a single-date box and rejects it.
	The server accepts either spelling, so only route options are rewritten.
	"""
	if not isinstance(filters, dict):
		filters = {f[0]: [f[1], f[2]] for f in filters}

	options = {}
	for field, value in filters.items():
		if field == "docstatus":
			continue
		if isinstance(value, (list, tuple)) and value and str(value[0]).lower() == "between":
			value = ["Between", value[1]]
		options[field] = value
	return options
