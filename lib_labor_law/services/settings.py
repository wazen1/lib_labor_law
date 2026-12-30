"""Cached access to Libya Labor Law Settings."""

import frappe
from frappe.utils import cint, flt


DEFAULTS = {
	"enabled": 1,
	"probation_working_days": 30,
	"annual_leave_days": 30,
	"extended_annual_leave_days": 45,
	"extended_leave_age": 50,
	"extended_leave_service_years": 20,
	"min_continuous_annual_leave": 15,
	"emergency_max_per_request": 3,
	"emergency_max_per_year": 12,
	"sick_max_continuous": 45,
	"sick_max_intermittent": 60,
	"sick_max_per_year": 90,
	"maternity_days": 98,
	"maternity_multiple_days": 112,
	"hajj_days": 20,
	"marriage_days": 14,
	"iddah_days": 130,
	"overtime_max_daily_hours": 3,
	"overtime_min_multiplier": 1.5,
	"weekly_rest_min_multiplier": 2.0,
	"max_daily_hours": 10,
	"max_weekly_hours": 48,
	"deduction_cap_ratio": 0.25,
	"retirement_age_male": 65,
	"retirement_age_female": 60,
	"national_workforce_ratio": 75,
	"fixed_term_max_years": 2,
	"nursing_months": 18,
	"nursing_daily_minutes": 60,
	"annual_leave_types": "الإجازة السنوية\nإجازة سنوية",
	"emergency_leave_types": "الإجازة الطارئة",
	"sick_leave_types": "الإجازة المرضية\nإجازة مرضية",
	"maternity_leave_types": "إجازة وضع (الأمومة)",
	"hajj_leave_types": "إجازة فريضة الحج",
	"marriage_leave_types": "إجازة الزواج",
	"iddah_leave_types": "إجازة وفاة الزوج (العدة)",
	"exam_leave_types": "إجازة الامتحانات",
}


def get_settings():
	if not frappe.db.exists("DocType", "Libya Labor Law Settings"):
		return frappe._dict(DEFAULTS)
	try:
		doc = frappe.get_cached_doc("Libya Labor Law Settings")
	except Exception:
		return frappe._dict(DEFAULTS)
	values = frappe._dict(DEFAULTS)
	for key in DEFAULTS:
		if doc.get(key) not in (None, ""):
			values[key] = doc.get(key)
	values.enabled = cint(values.enabled)
	return values


def is_enabled():
	return bool(cint(get_settings().enabled))


def split_types(value):
	return [item.strip() for item in (value or "").splitlines() if item.strip()]


def leave_types_for(kind):
	settings = get_settings()
	return split_types(settings.get(f"{kind}_leave_types"))


def as_float(value, default=0):
	return flt(value if value not in (None, "") else default)
