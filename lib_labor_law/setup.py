"""Install and migrate setup for Libyan labour-law compliance."""

import frappe
from frappe.custom.doctype.custom_field.custom_field import create_custom_fields

from lib_labor_law.services.settings import get_settings, leave_types_for


EMPLOYEE_FIELDS = {
	"Employee": [
		{
			"fieldname": "labor_law_section",
			"label": "امتثال قانون علاقات العمل",
			"fieldtype": "Section Break",
			"insert_after": "libyan_identity_issue_place",
		},
		{
			"fieldname": "labor_is_libyan",
			"label": "موظف ليبي",
			"fieldtype": "Check",
			"default": "1",
			"insert_after": "labor_law_section",
		},
		{
			"fieldname": "labor_social_security_no",
			"label": "رقم التسجيل بالضمان الاجتماعي",
			"fieldtype": "Data",
			"insert_after": "labor_is_libyan",
		},
		{
			"fieldname": "labor_work_permit_column",
			"fieldtype": "Column Break",
			"insert_after": "labor_social_security_no",
		},
		{
			"fieldname": "labor_work_permit_no",
			"label": "رقم ترخيص العمل",
			"fieldtype": "Data",
			"insert_after": "labor_work_permit_column",
		},
		{
			"fieldname": "labor_work_permit_expiry",
			"label": "انتهاء ترخيص العمل",
			"fieldtype": "Date",
			"insert_after": "labor_work_permit_no",
		},
		{
			"fieldname": "labor_annual_entitlement",
			"label": "الاستحقاق السنوي وفق المادة 30",
			"fieldtype": "Int",
			"read_only": 1,
			"insert_after": "labor_work_permit_expiry",
		},
		{
			"fieldname": "labor_hajj_taken",
			"label": "تمتع بإجازة الحج",
			"fieldtype": "Check",
			"read_only": 1,
			"insert_after": "labor_annual_entitlement",
		},
		{
			"fieldname": "labor_marriage_leave_taken",
			"label": "تمتع بإجازة الزواج",
			"fieldtype": "Check",
			"read_only": 1,
			"insert_after": "labor_hajj_taken",
		},
		{
			"fieldname": "labor_last_childbirth_date",
			"label": "تاريخ آخر وضع",
			"fieldtype": "Date",
			"insert_after": "labor_marriage_leave_taken",
		},
		{
			"fieldname": "labor_medical_exam_date",
			"label": "تاريخ الكشف الطبي",
			"fieldtype": "Date",
			"insert_after": "labor_last_childbirth_date",
		},
		{
			"fieldname": "labor_allow_maternity_exit",
			"label": "إنهاء أثناء الأمومة لسبب مشروع",
			"fieldtype": "Check",
			"insert_after": "labor_medical_exam_date",
		},
	]
}

LEAVE_FIELDS = {
	"Leave Application": [
		{
			"fieldname": "labor_multiple_birth",
			"label": "ولادة أكثر من طفل",
			"fieldtype": "Check",
			"insert_after": "leave_type",
		},
		{
			"fieldname": "labor_medical_committee",
			"label": "معروض على اللجنة الطبية",
			"fieldtype": "Check",
			"insert_after": "labor_multiple_birth",
		},
	]
}

CONTRACT_FIELDS = {
	"Employment Contract": [
		{
			"fieldname": "labor_renewal_count",
			"label": "عدد مرات تجديد العقد محدد المدة",
			"fieldtype": "Int",
			"insert_after": "contract_type",
		}
	]
}


def after_install():
	setup_all()


def after_migrate():
	setup_all()


def setup_all():
	ensure_custom_fields()
	ensure_settings()
	ensure_leave_types()
	ensure_overtime_limits()
	ensure_workspace()
	backfill_annual_entitlements()


def backfill_annual_entitlements():
	if not frappe.db.has_column("Employee", "labor_annual_entitlement"):
		return
	from lib_labor_law.services.employee import annual_leave_entitlement

	for employee in frappe.get_all("Employee", pluck="name"):
		frappe.db.set_value(
			"Employee",
			employee,
			"labor_annual_entitlement",
			annual_leave_entitlement(employee),
			update_modified=False,
		)


def ensure_custom_fields():
	create_custom_fields(EMPLOYEE_FIELDS, ignore_validate=True, update=True)
	create_custom_fields(LEAVE_FIELDS, ignore_validate=True, update=True)
	if frappe.db.exists("DocType", "Employment Contract"):
		create_custom_fields(CONTRACT_FIELDS, ignore_validate=True, update=True)


def ensure_settings():
	if not frappe.db.exists("DocType", "Libya Labor Law Settings"):
		return
	doc = frappe.get_single("Libya Labor Law Settings")
	if not doc.enabled:
		doc.enabled = 1
	doc.save(ignore_permissions=True)


def ensure_leave_types():
	_ensure_leave_type(
		"إجازة الامتحانات",
		{
			"max_continuous_days_allowed": 0,
			"include_holiday": 0,
			"is_carry_forward": 0,
		},
	)
	for name in leave_types_for("annual"):
		if frappe.db.exists("Leave Type", name):
			frappe.db.set_value(
				"Leave Type",
				name,
				{"allow_encashment": 1, "max_leaves_allowed": 45},
				update_modified=False,
			)
	for name, continuous, maximum in (
		("الإجازة الطارئة", 3, 12),
		("الإجازة المرضية", 45, 90),
		("إجازة فريضة الحج", 20, 20),
		("إجازة الزواج", 14, 14),
		("إجازة وضع (الأمومة)", 112, 112),
		("إجازة وفاة الزوج (العدة)", 130, 130),
	):
		if frappe.db.exists("Leave Type", name):
			frappe.db.set_value(
				"Leave Type",
				name,
				{"max_continuous_days_allowed": continuous, "max_leaves_allowed": maximum},
				update_modified=False,
			)


def _ensure_leave_type(name, values):
	if frappe.db.exists("Leave Type", name):
		return
	doc = frappe.get_doc({"doctype": "Leave Type", "leave_type_name": name, **values})
	doc.insert(ignore_permissions=True)


def ensure_overtime_limits():
	settings = get_settings()
	if frappe.db.exists("Overtime Type", "إضافي أيام العمل"):
		frappe.db.set_value(
			"Overtime Type",
			"إضافي أيام العمل",
			{
				"maximum_overtime_hours_allowed": settings.overtime_max_daily_hours,
				"standard_multiplier": max(
					frappe.db.get_value("Overtime Type", "إضافي أيام العمل", "standard_multiplier") or 0,
					settings.overtime_min_multiplier,
				),
			},
			update_modified=False,
		)
	if frappe.db.exists("Overtime Type", "إضافي عطلة نهاية الأسبوع"):
		frappe.db.set_value(
			"Overtime Type",
			"إضافي عطلة نهاية الأسبوع",
			{"weekend_multiplier": settings.weekly_rest_min_multiplier, "applicable_for_weekend": 1},
			update_modified=False,
		)
	if frappe.db.exists("Overtime Type", "إضافي العطلات الرسمية"):
		current = frappe.db.get_value("Overtime Type", "إضافي العطلات الرسمية", "public_holiday_multiplier") or 0
		frappe.db.set_value(
			"Overtime Type",
			"إضافي العطلات الرسمية",
			{
				"applicable_for_public_holiday": 1,
				"public_holiday_multiplier": max(current, settings.weekly_rest_min_multiplier),
			},
			update_modified=False,
		)


def ensure_workspace():
	name = "قانون علاقات العمل"
	if frappe.db.exists("Workspace", name):
		return
	if not frappe.db.exists("DocType", "Libya Labor Law Settings"):
		return
	frappe.get_doc(
		{
			"doctype": "Workspace",
			"name": name,
			"label": name,
			"title": name,
			"module": "Lib Labor Law",
			"app": "lib_labor_law",
			"public": 1,
			"is_hidden": 0,
			"icon": "file",
			"content": '[{"id":"hdr","type":"header","data":{"text":"امتثال قانون علاقات العمل","level":4,"col":12}},{"id":"sc1","type":"shortcut","data":{"shortcut_name":"إعدادات القانون","col":4}},{"id":"sc2","type":"shortcut","data":{"shortcut_name":"تسوية نهاية الخدمة","col":4}},{"id":"sc3","type":"shortcut","data":{"shortcut_name":"شهادة خدمة","col":4}}]',
			"shortcuts": [
				{"type": "DocType", "link_to": "Libya Labor Law Settings", "label": "إعدادات القانون"},
				{"type": "DocType", "link_to": "End of Service Settlement", "label": "تسوية نهاية الخدمة"},
				{"type": "DocType", "link_to": "Service Certificate", "label": "شهادة خدمة"},
			],
			"links": [
				{"type": "Card Break", "label": "المستندات"},
				{"type": "Link", "link_type": "DocType", "link_to": "Libya Labor Law Settings", "label": "إعدادات القانون"},
				{"type": "Link", "link_type": "DocType", "link_to": "Nursing Permission", "label": "إذن الرضاعة"},
				{"type": "Link", "link_type": "DocType", "link_to": "End of Service Settlement", "label": "تسوية نهاية الخدمة"},
				{"type": "Link", "link_type": "DocType", "link_to": "Service Certificate", "label": "شهادة خدمة"},
				{"type": "Link", "link_type": "DocType", "link_to": "Work Accident Report", "label": "بلاغ حادث عمل"},
			],
		}
	).insert(ignore_permissions=True)
