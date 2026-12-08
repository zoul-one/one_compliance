# Copyright (c) 2026, Zoul Technologies Private Limited and contributors
# For license information, please see license.txt

import frappe
from frappe.model.document import Document
from frappe.model.mapper import get_mapped_doc



class ComplianceCategory(Document):
    def validate(self):
        self.validate_head_of_department()
        self.validate_duplicate_compliance_executives()

    def validate_head_of_department(self):
        if not self.department:
            return

        hod = frappe.db.get_value(
            "Department",
            self.department,
            "head_of_department"
        )

        if not hod:
            frappe.throw(
                f"Please configure a Head of Department in the Department master for {self.department}."
            )

        if self.head_of_department != hod:
            self.head_of_department = hod

    def validate_duplicate_compliance_executives(self):
        employees = set()
        duplicates = set()

        for row in self.compliance_executive:
            if not row.employee:
                continue

            if row.employee in employees:
                duplicates.add(row.employee)
            else:
                employees.add(row.employee)

        if duplicates:
            frappe.throw(
                "The following Employees are added more than once in Compliance Executives: "
                + ", ".join(sorted(duplicates))
            )


@frappe.whitelist()
def custom_button_for_sub_category(source_name, target_doc=None):
	"""Method to get Compliance Sub Category for custom button using mapdoc."""

	def set_missing_values(source, target):
		target.compliance_category = source.compliance_category

	doc = get_mapped_doc(
		"Compliance Category",
		source_name,
		{
			"Compliance Category": {
				"doctype": "Compliance Sub Category",
			},
		},
		target_doc,
		set_missing_values,
	)
	return doc

@frappe.whitelist()
def fetch_employees(department):
	''' Method to fetch employees based on department '''
	employee_list = frappe.db.get_list('Employee', filters={'department':department}, fields=['name', 'employee_name', 'designation'])
	return employee_list