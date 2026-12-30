"""Employee-file rules under Labour Relations Law No. 12 of 2010."""

import re

import frappe
from frappe import _
from frappe.utils import cint, cstr, date_diff, getdate, nowdate

from lib_labor_law.services.settings import get_settings, is_enabled

_ARABIC_DIGITS = str.maketrans("٠١٢٣٤٥٦٧٨٩۰۱۲۳۴۵۶۷۸۹", "01234567890123456789")
FEMALE_VALUES = {"Female", "female", "أنثى", "انثى"}
MALE_VALUES = {"Male", "male", "ذكر"}


def is_female(employee_or_gender):
	gender = employee_or_gender
	if not isinstance(employee_or_gender, str):
		gender = employee_or_gender.get("gender") if hasattr(employee_or_gender, "get") else None
	return cstr(gender).strip() in FEMALE_VALUES


def is_libyan(doc):
	if doc.meta.has_field("labor_is_libyan"):
		return cint(doc.get("labor_is_libyan"))
	return True


def years_between(start, end=None):
	if not start:
		return 0
	end = getdate(end or nowdate())
	start = getdate(start)
	years = end.year - start.year
	if (end.month, end.day) < (start.month, start.day):
		years -= 1
	return max(years, 0)


def annual_leave_entitlement(employee, on_date=None):
	settings = get_settings()
	on_date = getdate(on_date or nowdate())
	if isinstance(employee, str):
		employee = frappe.get_cached_doc("Employee", employee)
	age = years_between(employee.date_of_birth, on_date) if employee.date_of_birth else 0
	service = years_between(employee.date_of_joining, on_date) if employee.date_of_joining else 0
	if age >= cint(settings.extended_leave_age) or service >= cint(settings.extended_leave_service_years):
		return cint(settings.extended_annual_leave_days)
	return cint(settings.annual_leave_days)


def retirement_age_for(employee):
	settings = get_settings()
	return cint(settings.retirement_age_female if is_female(employee) else settings.retirement_age_male)


def validate_employee(doc, method=None):
	if not is_enabled():
		return

	if doc.meta.has_field("labor_annual_entitlement"):
		doc.labor_annual_entitlement = annual_leave_entitlement(doc)

	if is_libyan(doc):
		national_id = cstr(doc.get("libyan_national_id")).strip().translate(_ARABIC_DIGITS)
		if national_id:
			doc.libyan_national_id = national_id
		if national_id and not re.fullmatch(r"\d{12}", national_id):
			frappe.throw(_("يجب أن يتكون الرقم الوطني من 12 رقمًا بالضبط."))
		if doc.is_new() and not national_id:
			frappe.throw(_("الرقم الوطني إلزامي للموظف الليبي وفق ملف المادة 10 من قانون علاقات العمل."))
	else:
		if doc.is_new() and not cstr(doc.get("labor_work_permit_no")).strip():
			frappe.throw(_("ترخيص العمل إلزامي لغير الوطني وفق المادة 9 من قانون علاقات العمل."))
		expiry = doc.get("labor_work_permit_expiry")
		if expiry and getdate(expiry) < getdate(nowdate()) and doc.status == "Active":
			frappe.throw(_("ترخيص عمل غير الوطني منتهٍ. جدّد الترخيص قبل الإبقاء على حالة نشط."))

	if doc.date_of_birth and years_between(doc.date_of_birth) < 16:
		frappe.throw(_("لا يجوز تشغيل من تقل سنه عن ست عشرة سنة وفق المادة 27."))


def employee_age_on(employee, on_date=None):
	if isinstance(employee, str):
		employee = frappe.get_cached_doc("Employee", employee)
	return years_between(employee.date_of_birth, on_date) if employee.date_of_birth else 0


def days_until_retirement(employee, on_date=None):
	if isinstance(employee, str):
		employee = frappe.get_cached_doc("Employee", employee)
	if not employee.date_of_birth:
		return None
	on_date = getdate(on_date or nowdate())
	age_limit = retirement_age_for(employee)
	birth = getdate(employee.date_of_birth)
	retire_on = birth.replace(year=birth.year + age_limit)
	return date_diff(retire_on, on_date)
