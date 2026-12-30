app_name = "lib_labor_law"
app_title = "Lib Labor Law"
app_publisher = "Lib"
app_description = "امتثال الموارد البشرية لقانون علاقات العمل الليبي رقم 12 لسنة 2010"
app_email = "hr@lib.ly"
app_license = "mit"

required_apps = ["hrms"]

after_install = "lib_labor_law.setup.after_install"
after_migrate = "lib_labor_law.setup.after_migrate"

doc_events = {
	"Employee": {
		"validate": "lib_labor_law.services.employee.validate_employee",
		"on_update": "lib_labor_law.services.contracts.validate_employee_exit",
	},
	"Employment Contract": {
		"validate": "lib_labor_law.services.contracts.validate_contract",
	},
	"Leave Application": {
		"validate": "lib_labor_law.services.leaves.validate_leave_application",
		"on_submit": "lib_labor_law.services.leaves.mark_once_in_service_flags",
	},
	"Leave Allocation": {
		"validate": "lib_labor_law.services.leaves.validate_leave_allocation",
	},
	"Overtime Type": {
		"validate": "lib_labor_law.services.overtime.validate_overtime_type",
	},
	"Overtime Slip": {
		"validate": "lib_labor_law.services.overtime.validate_overtime_slip",
	},
	"Salary Slip": {
		"validate": "lib_labor_law.services.payroll.validate_salary_slip",
	},
}

scheduler_events = {
	"daily": ["lib_labor_law.tasks.daily"],
}

doctype_js = {
	"Employee": "public/js/employee.js",
	"Leave Application": "public/js/leave_application.js",
	"Employment Contract": "public/js/employment_contract.js",
}
