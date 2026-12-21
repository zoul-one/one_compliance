
import frappe

APP = "one_compliance"
PARENT = "One Compliance"
LOGO = "/assets/one_compliance/images/one-compliance-logo.svg"

PARENT_ICON = {
    "icon_type": "App",
    "link_type": "External",
    "link_to": None,
    "link": None,
    "logo_url": LOGO,
    "parent_icon": None,
}

# Link icon to the One Compliance sidebar (the old default behaviour).
HOME_ICON = {
    "label": "One Compliance Home",
    "icon_type": "Link",
    "link_type": "Workspace Sidebar",
    "link_to": "One Compliance",
    "link": None,
    "icon": "money-coins-1",
}

# App icons with External links: the only kind Frappe keeps visible
# for a plain URL. "App" must be this app to pass the permission check.
PAGE_ICONS = [
    ("Executive Dashboard", "/app/employee-executive-dashboard"),
    ("Associate Dashboard", "/app/employee-associate-dashboard"),
    ("Manager Dashboard", "/app/employee-manager-dashboard"),
    ("HR Overview", "/app/hr-overview"),
    ("Compliance Desk", "/app/compliance-desk-dashboard"),
]


def _upsert_icon(label, values):
    """Create or update one Desktop Icon owned by this app."""
    values = {**values, "app": APP}

    if frappe.db.exists("Desktop Icon", label):
        owner_app = frappe.db.get_value("Desktop Icon", label, "app")
        if owner_app and owner_app != APP:
            frappe.log_error(
                f"Desktop Icon '{label}' belongs to app '{owner_app}', not {APP}. Left unchanged.",
                "One Compliance desktop icons",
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


def ensure_desktop_icons():
    if not frappe.db.exists("DocType", "Desktop Icon"):
        return

    try:
        if not _upsert_icon(PARENT, PARENT_ICON):
            return

        _upsert_icon(HOME_ICON["label"], {**HOME_ICON, "parent_icon": PARENT})

        for label, route in PAGE_ICONS:
            _upsert_icon(label, {
                "icon_type": "App",
                "link_type": "External",
                "link_to": None,
                "link": route,
                "parent_icon": PARENT,
            })

        frappe.db.commit()

        from frappe.desk.doctype.desktop_icon.desktop_icon import clear_every_users_desktop_icons
        clear_every_users_desktop_icons()
    except Exception:
        frappe.db.rollback()
        frappe.log_error(frappe.get_traceback(), "One Compliance desktop icons")
