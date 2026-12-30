import frappe
from frappe.model.document import Document


class ServiceCertificate(Document):
	def validate(self):
		employee = frappe.get_cached_doc("Employee", self.employee)
		self.employee_name = employee.employee_name
		self.designation = employee.designation
		self.date_of_joining = employee.date_of_joining
		if not self.relieving_date:
			self.relieving_date = employee.relieving_date
