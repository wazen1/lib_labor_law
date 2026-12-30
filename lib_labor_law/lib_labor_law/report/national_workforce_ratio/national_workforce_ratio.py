import frappe
from frappe.utils import cint, flt

from lib_labor_law.services.settings import get_settings


def execute(filters=None):
	settings = get_settings()
	employees = frappe.get_all(
		"Employee",
		filters={"status": "Active"},
		fields=["name", "labor_is_libyan"] if frappe.db.has_column("Employee", "labor_is_libyan") else ["name"],
	)
	total = len(employees)
	libyan = sum(1 for row in employees if cint(row.get("labor_is_libyan", 1)))
	ratio = (libyan / total * 100) if total else 0
	minimum = flt(settings.national_workforce_ratio)
	columns = [
		{"label": "البند", "fieldname": "label", "fieldtype": "Data", "width": 240},
		{"label": "القيمة", "fieldname": "value", "fieldtype": "Data", "width": 140},
	]
	data = [
		{"label": "إجمالي العاملين النشطين", "value": total},
		{"label": "العمالة الوطنية", "value": libyan},
		{"label": "النسبة الحالية", "value": f"{ratio:.1f}%"},
		{"label": "الحد الأدنى وفق المادة 51", "value": f"{minimum:.0f}%"},
		{"label": "الحالة", "value": "مستوفاة" if ratio + 0.001 >= minimum else "دون الحد"},
	]
	return columns, data
