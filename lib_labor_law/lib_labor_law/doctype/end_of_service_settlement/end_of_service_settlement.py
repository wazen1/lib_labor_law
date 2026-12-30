from frappe.model.document import Document

from lib_labor_law.services.settlement import build_settlement_values


class EndOfServiceSettlement(Document):
	def validate(self):
		values = build_settlement_values(self.employee, self.relieving_date, self.last_salary)
		self.unused_leave_days = values["unused_leave_days"]
		self.unused_leave_amount = values["unused_leave_amount"]
		self.gratuity_amount = values["gratuity_amount"]
		self.total_payable = values["total_payable"]
