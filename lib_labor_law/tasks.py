"""Daily labour-law monitoring. Creates desk notifications only."""

import frappe
from frappe.utils import add_days, cint, getdate, nowdate

from lib_labor_law.services.employee import days_until_retirement
from lib_labor_law.services.leaves import _year_bounds
from lib_labor_law.services.settings import get_settings, is_enabled, leave_types_for


def daily():
	if not is_enabled():
		return
	notify_upcoming_retirements()
	notify_missing_continuous_annual_leave()
	notify_expiring_work_permits()


def _notify(user, subject, document_type=None, document_name=None):
	if not user:
		return
	frappe.get_doc(
		{
			"doctype": "Notification Log",
			"subject": subject,
			"for_user": user,
			"type": "Alert",
			"document_type": document_type,
			"document_name": document_name,
		}
	).insert(ignore_permissions=True)


def _hr_users():
	return frappe.get_all(
		"Has Role",
		filters={"role": ("in", ["HR Manager", "HR User"]), "parenttype": "User"},
		pluck="parent",
	)


def notify_upcoming_retirements():
	today = getdate(nowdate())
	for employee in frappe.get_all(
		"Employee",
		filters={"status": "Active"},
		fields=["name", "employee_name", "date_of_birth", "gender", "user_id"],
	):
		remaining = days_until_retirement(employee, today)
		if remaining in (180, 90, 30, 7):
			subject = f"اقتراب سن انتهاء الخدمة: {employee.employee_name} خلال {remaining} يومًا"
			for user in set(_hr_users()):
				_notify(user, subject, "Employee", employee.name)


def notify_missing_continuous_annual_leave():
	settings = get_settings()
	minimum = cint(settings.min_continuous_annual_leave)
	year_start, year_end = _year_bounds(nowdate())
	# Start reminding in October so HR can plan the remaining months.
	if getdate(nowdate()).month < 10:
		return
	annual_types = leave_types_for("annual")
	if not annual_types:
		return
	for employee in frappe.get_all("Employee", filters={"status": "Active"}, pluck="name"):
		leaves = frappe.get_all(
			"Leave Application",
			filters={
				"employee": employee,
				"leave_type": ("in", annual_types),
				"docstatus": 1,
				"status": "Approved",
				"from_date": (">=", year_start),
				"to_date": ("<=", year_end),
			},
			fields=["from_date", "to_date", "total_leave_days"],
		)
		has_continuous = any(cint(row.total_leave_days) >= minimum for row in leaves)
		if not has_continuous:
			for user in set(_hr_users()):
				_notify(
					user,
					f"الموظف {employee} لم يتمتع بإجازة سنوية متصلة لا تقل عن {minimum} يومًا هذا العام",
					"Employee",
					employee,
				)


def notify_expiring_work_permits():
	limit = add_days(nowdate(), 30)
	if not frappe.db.has_column("Employee", "labor_work_permit_expiry"):
		return
	for employee in frappe.get_all(
		"Employee",
		filters={
			"status": "Active",
			"labor_is_libyan": 0,
			"labor_work_permit_expiry": ("<=", limit),
		},
		fields=["name", "employee_name", "labor_work_permit_expiry"],
	):
		for user in set(_hr_users()):
			_notify(
				user,
				f"ترخيص عمل {employee.employee_name} ينتهي في {employee.labor_work_permit_expiry}",
				"Employee",
				employee.name,
			)
