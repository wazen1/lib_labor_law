import frappe
from frappe.tests.utils import FrappeTestCase
from frappe.utils import add_days, nowdate

from lib_labor_law.services.employee import annual_leave_entitlement, years_between
from lib_labor_law.services.payroll import _is_loan_deduction
from lib_labor_law.services.settlement import daily_rate, expatriate_gratuity


class TestLaborRules(FrappeTestCase):
	def test_years_between_counts_completed_years(self):
		self.assertEqual(years_between("2000-01-01", "2020-01-01"), 20)
		self.assertEqual(years_between("2000-01-02", "2020-01-01"), 19)

	def test_daily_rate_uses_thirty_day_month(self):
		self.assertEqual(daily_rate(3000), 100)

	def test_loan_deduction_detection(self):
		self.assertTrue(_is_loan_deduction("خصم سلفة مالية"))
		self.assertTrue(_is_loan_deduction("قسط القرض الحسن - نقل"))
		self.assertFalse(_is_loan_deduction("استقطاع الضمان الاجتماعي - 5.125%"))
		self.assertFalse(_is_loan_deduction("ضريبة الجهاد"))

	def test_annual_entitlement_extends_after_twenty_service_years(self):
		employee = frappe.get_doc(
			{
				"doctype": "Employee",
				"first_name": "LaborLaw",
				"last_name": "Service",
				"gender": "Male",
				"date_of_birth": "1980-01-01",
				"date_of_joining": add_days(nowdate(), -21 * 365),
				"status": "Active",
				"company": frappe.defaults.get_user_default("company")
				or frappe.db.get_value("Company", {"is_group": 0}, "name"),
				"labor_is_libyan": 1,
				"libyan_national_id": "119800101234",
				"employee_number": "LL-TEST-21Y",
			}
		)
		employee.insert(ignore_permissions=True)
		try:
			self.assertEqual(annual_leave_entitlement(employee.name), 45)
		finally:
			frappe.delete_doc("Employee", employee.name, force=True)

	def test_expatriate_gratuity_skipped_for_libyan(self):
		employee = frappe.get_doc(
			{
				"doctype": "Employee",
				"first_name": "LaborLaw",
				"last_name": "Libyan",
				"gender": "Female",
				"date_of_birth": "1990-01-01",
				"date_of_joining": "2018-01-01",
				"status": "Active",
				"company": frappe.defaults.get_user_default("company")
				or frappe.db.get_value("Company", {"is_group": 0}, "name"),
				"labor_is_libyan": 1,
				"libyan_national_id": "219900101234",
				"employee_number": "LL-TEST-LIB",
			}
		)
		employee.insert(ignore_permissions=True)
		try:
			self.assertEqual(expatriate_gratuity(employee.name, 2000, nowdate()), 0)
		finally:
			frappe.delete_doc("Employee", employee.name, force=True)
