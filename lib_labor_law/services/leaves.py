"""Leave rules from Chapter Four of Labour Relations Law No. 12 of 2010."""

import frappe
from frappe import _
from frappe.utils import cint, date_diff, flt, getdate

from lib_labor_law.services.employee import annual_leave_entitlement, is_female
from lib_labor_law.services.settings import get_settings, is_enabled, leave_types_for


def _leave_days(doc):
	if flt(doc.total_leave_days):
		return flt(doc.total_leave_days)
	if doc.from_date and doc.to_date:
		days = date_diff(doc.to_date, doc.from_date) + 1
		if cint(doc.half_day):
			days -= 0.5
		return days
	return 0


def _year_bounds(date_value):
	date_value = getdate(date_value)
	return f"{date_value.year}-01-01", f"{date_value.year}-12-31"


def _approved_days(employee, leave_types, from_date, to_date, exclude=None):
	if not leave_types:
		return 0
	filters = {
		"employee": employee,
		"leave_type": ("in", leave_types),
		"docstatus": 1,
		"status": "Approved",
		"from_date": (">=", from_date),
		"to_date": ("<=", to_date),
	}
	if exclude:
		filters["name"] = ("!=", exclude)
	rows = frappe.get_all("Leave Application", filters=filters, fields=["total_leave_days"])
	return sum(flt(row.total_leave_days) for row in rows)


def _has_prior_leave(employee, leave_types, exclude=None):
	if not leave_types:
		return False
	filters = {
		"employee": employee,
		"leave_type": ("in", leave_types),
		"docstatus": 1,
		"status": "Approved",
	}
	if exclude:
		filters["name"] = ("!=", exclude)
	return bool(frappe.db.exists("Leave Application", filters))


def validate_leave_application(doc, method=None):
	if not is_enabled():
		return

	settings = get_settings()
	days = _leave_days(doc)
	leave_type = doc.leave_type
	year_start, year_end = _year_bounds(doc.from_date or doc.to_date)

	if leave_type in leave_types_for("emergency"):
		if days > cint(settings.emergency_max_per_request):
			frappe.throw(
				_("الإجازة الطارئة لا تزيد على {0} أيام في المرة الواحدة وفق المادة 31.").format(
					cint(settings.emergency_max_per_request)
				)
			)
		used = _approved_days(doc.employee, leave_types_for("emergency"), year_start, year_end, doc.name)
		if used + days > cint(settings.emergency_max_per_year):
			frappe.throw(
				_("رصيد الإجازة الطارئة السنوي {0} يومًا وقد استُهلك منه {1}.").format(
					cint(settings.emergency_max_per_year), used
				)
			)

	if leave_type in leave_types_for("sick"):
		continuous = date_diff(doc.to_date, doc.from_date) + 1 if doc.from_date and doc.to_date else days
		if continuous > cint(settings.sick_max_continuous) and not cint(doc.get("labor_medical_committee")):
			frappe.throw(
				_(
					"الإجازة المرضية المتصلة لا تزيد على {0} يومًا إلا بعد العرض على اللجنة الطبية وفق المادة 33."
				).format(cint(settings.sick_max_continuous))
			)
		used = _approved_days(doc.employee, leave_types_for("sick"), year_start, year_end, doc.name)
		if used + days > cint(settings.sick_max_per_year):
			frappe.throw(
				_("مدة الإجازة المرضية لا تزيد على ثلاثة أشهر خلال السنة وفق المادة 33.")
			)
		if used + days > cint(settings.sick_max_intermittent) and continuous <= cint(
			settings.sick_max_continuous
		):
			if not cint(doc.get("labor_medical_committee")):
				frappe.throw(
					_(
						"الإجازة المرضية المتقطعة لا تزيد على {0} يومًا في السنة إلا بعد العرض على اللجنة الطبية."
					).format(cint(settings.sick_max_intermittent))
				)

	if leave_type in leave_types_for("hajj"):
		if days > cint(settings.hajj_days):
			frappe.throw(_("إجازة فريضة الحج مدتها {0} يومًا وفق المادة 34.").format(cint(settings.hajj_days)))
		if _has_prior_leave(doc.employee, leave_types_for("hajj"), doc.name):
			frappe.throw(_("إجازة فريضة الحج تُمنح مرة واحدة طوال مدة الخدمة وفق المادة 34."))

	if leave_type in leave_types_for("marriage"):
		if days > cint(settings.marriage_days):
			frappe.throw(_("إجازة الزواج مدتها {0} يومًا وفق المادة 34.").format(cint(settings.marriage_days)))
		if _has_prior_leave(doc.employee, leave_types_for("marriage"), doc.name):
			frappe.throw(_("إجازة الزواج تُمنح مرة واحدة طوال مدة الخدمة وفق المادة 34."))

	if leave_type in leave_types_for("iddah"):
		employee = frappe.get_cached_doc("Employee", doc.employee)
		if not is_female(employee):
			frappe.throw(_("إجازة العدة مقررة للمرأة عند وفاة زوجها وفق المادة 34."))
		if days > cint(settings.iddah_days):
			frappe.throw(
				_("إجازة العدة مدتها أربعة أشهر وعشرة أيام وفق المادة 34.")
			)

	if leave_type in leave_types_for("maternity"):
		employee = frappe.get_cached_doc("Employee", doc.employee)
		if not is_female(employee):
			frappe.throw(_("إجازة الأمومة مقررة للمرأة العاملة وفق المادة 25."))
		limit = cint(
			settings.maternity_multiple_days
			if cint(doc.get("labor_multiple_birth"))
			else settings.maternity_days
		)
		if days > limit:
			frappe.throw(_("مدة إجازة الأمومة لا تتجاوز {0} يومًا وفق المادة 25.").format(limit))


def validate_leave_allocation(doc, method=None):
	if not is_enabled():
		return
	if doc.leave_type not in leave_types_for("annual"):
		return
	entitlement = annual_leave_entitlement(doc.employee, doc.to_date or doc.from_date)
	allocated = flt(doc.new_leaves_allocated)
	if allocated > entitlement:
		frappe.throw(
			_(
				"الاستحقاق السنوي لهذا الموظف {0} يومًا وفق المادة 30. لا تخصص أكثر من ذلك."
			).format(entitlement)
		)


def mark_once_in_service_flags(doc, method=None):
	if not is_enabled() or doc.status != "Approved":
		return
	updates = {}
	if doc.leave_type in leave_types_for("hajj"):
		updates["labor_hajj_taken"] = 1
	if doc.leave_type in leave_types_for("marriage"):
		updates["labor_marriage_leave_taken"] = 1
	if doc.leave_type in leave_types_for("maternity") and doc.to_date:
		updates["labor_last_childbirth_date"] = doc.to_date
	if updates:
		frappe.db.set_value("Employee", doc.employee, updates, update_modified=False)
