"""Working-time and overtime rules from Articles 13 to 16."""

import frappe
from frappe import _
from frappe.utils import cint, flt

from lib_labor_law.services.settings import get_settings, is_enabled


def validate_overtime_type(doc, method=None):
	if not is_enabled():
		return
	settings = get_settings()
	max_daily = flt(settings.overtime_max_daily_hours)
	if flt(doc.maximum_overtime_hours_allowed) > max_daily and not cint(doc.applicable_for_weekend) and not cint(
		doc.applicable_for_public_holiday
	):
		frappe.throw(
			_("ساعات العمل الإضافي في يوم العمل لا تتجاوز {0} ساعات وفق المادة 16.").format(max_daily)
		)
	if flt(doc.standard_multiplier) and flt(doc.standard_multiplier) < flt(settings.overtime_min_multiplier):
		frappe.throw(
			_("مقابل العمل الإضافي لا يقل عن {0} من الأجر المعتاد وفق المادة 16.").format(
				flt(settings.overtime_min_multiplier)
			)
		)
	if cint(doc.applicable_for_weekend) and flt(doc.weekend_multiplier) < flt(
		settings.weekly_rest_min_multiplier
	):
		frappe.throw(
			_(
				"العمل في يوم الراحة الأسبوعية يستحق يومًا بديلًا أو أجرًا مضاعفًا وفق المادة 16."
			)
		)


def validate_overtime_slip(doc, method=None):
	if not is_enabled():
		return
	settings = get_settings()
	max_daily = flt(settings.overtime_max_daily_hours)
	for detail in doc.overtime_details or []:
		duration = flt(detail.overtime_duration)
		overtime_type = frappe.get_cached_doc("Overtime Type", detail.overtime_type)
		is_rest_day = cint(overtime_type.applicable_for_weekend) or cint(
			overtime_type.applicable_for_public_holiday
		)
		if not is_rest_day and duration > max_daily:
			frappe.throw(
				_("ساعات العمل الإضافي في {0} تتجاوز الحد القانوني {1} ساعات.").format(
					detail.date, max_daily
				)
			)
