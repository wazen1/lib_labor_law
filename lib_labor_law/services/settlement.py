"""End-of-service calculations: unused leave, expatriate gratuity, service certificate."""

import frappe
from frappe.utils import cint, date_diff, flt, getdate

from lib_labor_law.services.employee import annual_leave_entitlement, is_libyan, years_between
from lib_labor_law.services.settings import get_settings, leave_types_for


def daily_rate(monthly_salary):
	return flt(monthly_salary) / 30.0


def unused_annual_leave_days(employee, as_on):
	leave_types = leave_types_for("annual")
	if not leave_types:
		return 0
	as_on = getdate(as_on)
	allocated = frappe.db.sql(
		"""
		select ifnull(sum(total_leaves_allocated), 0)
		from `tabLeave Allocation`
		where employee=%s and docstatus=1 and leave_type in %s
			and from_date<=%s and to_date>=%s
		""",
		(employee, tuple(leave_types), as_on, as_on),
	)[0][0]
	taken = frappe.db.sql(
		"""
		select ifnull(sum(total_leave_days), 0)
		from `tabLeave Application`
		where employee=%s and docstatus=1 and status='Approved' and leave_type in %s
			and from_date>=%s and to_date<=%s
		""",
		(employee, tuple(leave_types), f"{as_on.year}-01-01", as_on),
	)[0][0]
	return max(flt(allocated) - flt(taken), 0)


def expatriate_gratuity(employee, last_salary, as_on):
	"""Article 78: half month per year through year 5, then one month per year, if not on social security."""
	emp = frappe.get_cached_doc("Employee", employee)
	if is_libyan(emp):
		return 0
	if emp.get("labor_social_security_no"):
		return 0
	years = years_between(emp.date_of_joining, as_on)
	if years <= 0:
		return 0
	first = min(years, 5)
	rest = max(years - 5, 0)
	return flt(last_salary) * (0.5 * first + rest)


def build_settlement_values(employee, relieving_date, last_salary):
	leave_days = unused_annual_leave_days(employee, relieving_date)
	leave_amount = leave_days * daily_rate(last_salary)
	gratuity = expatriate_gratuity(employee, last_salary, relieving_date)
	return {
		"unused_leave_days": leave_days,
		"unused_leave_amount": leave_amount,
		"gratuity_amount": gratuity,
		"annual_entitlement": annual_leave_entitlement(employee, relieving_date),
		"total_payable": leave_amount + gratuity,
	}
