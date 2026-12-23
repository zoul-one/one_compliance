from frappe.www.login import get_context as get_login_context

LOGO = "/assets/one_compliance/images/one-compliance-logo.svg"

no_cache = True


def get_context(context):
	# Redirects and login methods stay as Frappe sets them. Only the look is changed.
	get_login_context(context)
	context.title = "One Compliance"
	context.favicon = LOGO
	return context
