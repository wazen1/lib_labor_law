import frappe
from frappe.utils import flt

from lib_labor_law.services.employee import annual_leave_entitlement
from lib_labor_law.services.settlement import build_settlement_values


@frappe.whitelist()
def get_annual_entitlement(employee: str, on_date: str | None = None) -> int:
	frappe.has_permission("Employee", "read", employee, throw=True)
	return annual_leave_entitlement(employee, on_date)


@frappe.whitelist()
def preview_settlement(employee: str, relieving_date: str, last_salary: float) -> dict:
	frappe.has_permission("Employee", "read", employee, throw=True)
	return build_settlement_values(employee, relieving_date, flt(last_salary))
