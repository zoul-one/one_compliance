import hashlib

import frappe

APP = "one_compliance"
PARENT = "One Compliance"

ICON_DIR = "/assets/one_compliance/images/desk-icons"

PARENT_ICON = {
    "icon_type": "App",
    "link_type": "External",
    "link_to": None,
    "link": None,
    "parent_icon": None,
}

# Old child icon to the sidebar. No longer wanted: removed on migrate.
REMOVED_ICONS = ["One Compliance Home"]

# App icons with External links: the only kind Frappe keeps visible
# for a plain URL. "App" must be this app to pass the permission check.
# (label, route, svg file in public/images/desk-icons)
PAGE_ICONS = [
    ("Executive Dashboard", "/app/employee-executive-dashboard", "executive-dashboard.svg"),
    ("Associate Dashboard", "/app/employee-associate-dashboard", "associate-dashboard.svg"),
    ("Manager Dashboard", "/app/employee-manager-dashboard", "manager-dashboard.svg"),
    ("HR Overview", "/app/hr-overview", "hr-dashboard.svg"),
    ("Compliance Desk", "/app/compliance-desk-dashboard", "compliance-desk.svg"),
]


def _upsert_icon(label, values):
    """Create or update one Desktop Icon owned by this app."""
    values = {**values, "app": APP}

    if frappe.db.exists("Desktop Icon", label):
        owner_app = frappe.db.get_value("Desktop Icon", label, "app")
        if owner_app and owner_app != APP:
            frappe.log_error(
                title="One Compliance desktop icons",
                message=f"Desktop Icon '{label}' belongs to app '{owner_app}', not {APP}. Left unchanged.",
            )
            return False
        frappe.db.set_value("Desktop Icon", label, values, update_modified=False)
        return True

    icon = frappe.new_doc("Desktop Icon")
    icon.update({"label": label, **values})
    # The sidebar is a "Sidebar" record, not "Workspace Sidebar", so the
    # Dynamic Link check would reject it. Frappe seeds its own icons the same way.
    icon.flags.ignore_links = True
    icon.insert(ignore_permissions=True)
    return True


def _remove_icon(label):
    """Delete an icon this app created earlier. Icons of other apps are left alone."""
    if not frappe.db.exists("Desktop Icon", label):
        return
    if frappe.db.get_value("Desktop Icon", label, "app") not in (APP, None, ""):
        return
    frappe.delete_doc("Desktop Icon", label, ignore_permissions=True, force=True)


def _hook_logo():
    """Logo from add_to_apps_screen, so the desk icon matches the sidebar header."""
    apps = frappe.get_hooks("add_to_apps_screen", app_name=APP) or [{}]
    return apps[0].get("logo") or None


def _icon_url(filename):
    """URL with a hash of the file, so it changes whenever the SVG changes
    and browsers never show a cached old copy."""
    path = frappe.get_app_path(APP, "public", "images", "desk-icons", filename)
    try:
        with open(path, "rb") as f:
            version = hashlib.md5(f.read()).hexdigest()[:8]
    except OSError:
        version = "0"
    return f"{ICON_DIR}/{filename}?v={version}"


def ensure_desktop_icons():
    if not frappe.db.exists("DocType", "Desktop Icon"):
        return

    try:
        logo = _hook_logo()
        if not _upsert_icon(PARENT, {**PARENT_ICON, "logo_url": logo}):
            return

        for label in REMOVED_ICONS:
            _remove_icon(label)

        for label, route, svg in PAGE_ICONS:
            _upsert_icon(label, {
                "icon_type": "App",
                "link_type": "External",
                "link_to": None,
                "link": route,
                "logo_url": _icon_url(svg),
                "parent_icon": PARENT,
            })

        frappe.db.commit()

        from frappe.desk.doctype.desktop_icon.desktop_icon import clear_every_users_desktop_icons
        clear_every_users_desktop_icons()
    except Exception:
        frappe.db.rollback()
        frappe.log_error(title="One Compliance desktop icons", message=frappe.get_traceback())