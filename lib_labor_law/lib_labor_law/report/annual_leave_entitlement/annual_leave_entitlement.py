import frappe

from lib_labor_law.services.employee import annual_leave_entitlement, years_between


def execute(filters=None):
	columns = [
		{"label": "الموظف", "fieldname": "employee", "fieldtype": "Link", "options": "Employee", "width": 140},
		{"label": "الاسم", "fieldname": "employee_name", "fieldtype": "Data", "width": 180},
		{"label": "العمر", "fieldname": "age", "fieldtype": "Int", "width": 80},
		{"label": "سنوات الخدمة", "fieldname": "service_years", "fieldtype": "Int", "width": 110},
		{"label": "الاستحقاق القانوني", "fieldname": "entitlement", "fieldtype": "Int", "width": 130},
	]
	data = []
	for employee in frappe.get_all(
		"Employee",
		filters={"status": "Active"},
		fields=["name", "employee_name", "date_of_birth", "date_of_joining"],
		order_by="employee_name",
	):
		data.append(
			{
				"employee": employee.name,
				"employee_name": employee.employee_name,
				"age": years_between(employee.date_of_birth) if employee.date_of_birth else 0,
				"service_years": years_between(employee.date_of_joining) if employee.date_of_joining else 0,
				"entitlement": annual_leave_entitlement(employee.name),
			}
		)
	return columns, data
