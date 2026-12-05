# Copyright (c) 2026, Zoul Technologies Private Limited and contributors
# For license information, please see license.txt

"""Per-user progress for the One Compliance onboarding.

Frappe keeps onboarding progress once for the whole site: a step ticked off is ticked off for
everyone, and a "Create Entry" step counts as done as soon as any record of its doctype exists.
One Compliance Onboarding is a tutorial each user goes through on their own, so its progress is
kept per user (as a user default) and the three calls the onboarding widget makes are wrapped to
read and write that instead. Every other onboarding is passed to Frappe untouched.

The steps themselves behave as configured in their Onboarding Step records: the same actions,
form tours and Frappe's own check that a step's work was actually done before it is ticked off.

Progress is stored as JSON: {"steps": {"<step name>": "is_complete" | "is_skipped"}, "show": 0|1}.
A finished onboarding stays hidden unless the user asked to see it again ("show").
"""

import json

import frappe
from frappe import _
from frappe.desk import desktop
from frappe.desk.doctype.module_onboarding.module_onboarding import can_update_step, capture_step_update
from frappe.desk.doctype.onboarding_step import onboarding_step
from frappe.utils import cint

ONBOARDING = "One Compliance Onboarding"
PROGRESS_KEY = "one_compliance_onboarding_progress"
STEP_FIELDS = ("is_complete", "is_skipped")


# -------------------------------------------------------------------------------------------------
# Wrappers for Frappe's onboarding calls (registered in hooks.override_whitelisted_methods)
# -------------------------------------------------------------------------------------------------


@frappe.whitelist()
@frappe.read_only()
def get_desktop_page(page: str):
	"""Frappe's workspace payload, with One Compliance Onboarding shown by this user's progress.

	Frappe leaves the onboarding out once it is complete site-wide, so it is always rebuilt here
	rather than adjusted.
	"""
	result = desktop.get_desktop_page(page)
	if not result or not result.get("onboardings") or not get_onboarding_doc():
		return result

	items = [o for o in result["onboardings"]["items"] if o.get("label") != ONBOARDING]
	if workspace_has_onboarding(page) and onboarding_visible():
		items.append(build_onboarding())

	result["onboardings"]["items"] = items
	return result


@frappe.whitelist()
def get_onboarding_steps(ob_steps: str | list):
	"""Frappe's step details, with this user's status on the One Compliance steps."""
	steps = onboarding_step.get_onboarding_steps(ob_steps)
	own_steps = get_step_names()
	if own_steps:
		progress = get_progress()
		for step in steps:
			if step.get("name") in own_steps:
				apply_progress(step, progress)
	return steps


@frappe.whitelist()
def update_onboarding_step(name: str | int, field: str, value: int | str):
	"""Tick off or skip a One Compliance step for this user only; anything else goes to Frappe."""
	if name not in get_step_names():
		return desktop.update_onboarding_step(name, field, value)

	if field not in STEP_FIELDS:
		return

	if not can_update_step(name):
		frappe.throw(_("You are not allowed to update this onboarding step"), frappe.PermissionError)

	value = cint(value)
	if field == "is_complete" and value:
		frappe.get_doc("Onboarding Step", name).throw_if_unfinished()

	progress = get_progress()
	if value:
		progress["steps"][name] = field
	elif progress["steps"].get(name) == field:
		progress["steps"].pop(name)

	save_progress(progress)
	capture_step_update(name, field, value)


# -------------------------------------------------------------------------------------------------
# Show / hide / reset, for the buttons on the One Compliance workspace
# -------------------------------------------------------------------------------------------------


@frappe.whitelist()
def show_onboarding():
	"""Show the onboarding to this user again, even if they have finished it."""
	progress = get_progress()
	progress["show"] = 1
	save_progress(progress)
	return True


@frappe.whitelist()
def hide_onboarding():
	"""Hide a finished onboarding again (its "Done" button)."""
	progress = get_progress()
	if progress["show"]:
		progress["show"] = 0
		save_progress(progress)
	return True


@frappe.whitelist()
def reset_onboarding():
	"""Clear this user's progress so the tutorial starts again from the first step."""
	save_progress({"steps": {}, "show": 0})
	return True


# -------------------------------------------------------------------------------------------------
# Helpers
# -------------------------------------------------------------------------------------------------


def get_onboarding_doc():
	if not frappe.db.exists("Module Onboarding", ONBOARDING):
		return None
	return frappe.get_cached_doc("Module Onboarding", ONBOARDING)


def get_step_names() -> set:
	doc = get_onboarding_doc()
	return {row.step for row in doc.steps} if doc else set()


def get_progress(user: str | None = None) -> dict:
	value = frappe.defaults.get_defaults_for(user or frappe.session.user).get(PROGRESS_KEY)
	if isinstance(value, list | tuple):
		value = value[0] if value else None

	try:
		progress = json.loads(value) if value else {}
	except ValueError:
		progress = {}

	if not isinstance(progress, dict):
		progress = {}
	if not isinstance(progress.get("steps"), dict):
		progress["steps"] = {}
	progress["show"] = cint(progress.get("show"))
	return progress


def save_progress(progress: dict, user: str | None = None):
	frappe.defaults.set_user_default(PROGRESS_KEY, json.dumps(progress), user or frappe.session.user)


def apply_progress(step: dict, progress: dict) -> dict:
	"""Replace the site-wide status Frappe gives a step with this user's."""
	status = progress["steps"].get(step.get("name"))
	step["is_complete"] = int(status == "is_complete")
	step["is_skipped"] = int(status == "is_skipped")
	return step


def is_finished(progress: dict) -> bool:
	"""Finished when every required step is done or skipped; optional steps never hold it up."""
	rows = get_onboarding_doc().steps
	required = [row for row in rows if not row.is_optional] or rows
	return all(progress["steps"].get(row.step) for row in required)


def onboarding_visible() -> bool:
	"""Whether this user should see the onboarding on the workspace."""
	if not frappe.get_system_settings("enable_onboarding"):
		return False

	doc = get_onboarding_doc()
	if not set(doc.get_allowed_roles()) & set(frappe.get_roles()):
		return False

	progress = get_progress()
	return bool(progress["show"]) or not is_finished(progress)


def workspace_has_onboarding(page: str) -> bool:
	"""Whether the workspace (with the site's customization applied) has the onboarding block."""
	workspace = desktop.Workspace(frappe.parse_json(page), minimal=True)
	try:
		blocks = json.loads(workspace.doc.content or "[]")
	except ValueError:
		return False

	return any(
		block.get("type") == "onboarding" and (block.get("data") or {}).get("onboarding_name") == ONBOARDING
		for block in blocks
	)


def build_onboarding() -> dict:
	"""The onboarding as the workspace block renders it, with this user's progress."""
	doc = get_onboarding_doc()
	progress = get_progress()
	return {
		"label": ONBOARDING,
		"title": _(doc.title),
		"items": [
			apply_progress(onboarding_step.get_step_details(row.step, row.is_optional), progress)
			for row in doc.steps
		],
	}
