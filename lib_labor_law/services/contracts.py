"""Employment-contract rules: probation, fixed term, notice, maternity protection."""

import frappe
from frappe import _
from frappe.utils import add_days, cint, date_diff, getdate

from lib_labor_law.services.employee import is_female
from lib_labor_law.services.settings import get_settings, is_enabled, leave_types_for


def validate_contract(doc, method=None):
	if not is_enabled() or doc.doctype != "Employment Contract":
		return

	settings = get_settings()
	probation = cint(doc.get("probation_period"))
	max_probation = cint(settings.probation_working_days)
	if probation and probation > max_probation:
		frappe.throw(
			_("فترة التجربة لا يجوز أن تتجاوز {0} يوم عمل فعلي وفق المادة 69.").format(max_probation)
		)
	if not probation:
		doc.probation_period = max_probation

	if doc.contract_type == "محدد المدة":
		if not doc.end_date:
			frappe.throw(_("حدد تاريخ نهاية العقد محدد المدة."))
		if doc.start_date and doc.end_date:
			days = date_diff(doc.end_date, doc.start_date) + 1
			max_days = cint(settings.fixed_term_max_years) * 365
			if days > max_days:
				frappe.throw(
					_("مدة العقد محدد المدة لا يجوز أن تتجاوز {0} سنة وفق المادة 70.").format(
						cint(settings.fixed_term_max_years)
					)
				)
		renewals = cint(doc.get("labor_renewal_count"))
		if renewals > 1:
			frappe.throw(_("العقد محدد المدة يُجدَّد مرة واحدة ثم يصبح غير محدد المدة وفق المادة 70."))


def validate_employee_exit(doc, method=None):
	"""Block termination during pregnancy or maternity leave unless HR records a lawful reason."""
	if not is_enabled():
		return
	if doc.status != "Left":
		return
	if not is_female(doc):
		return

	relieving = doc.relieving_date or doc.resignation_letter_date
	if not relieving:
		return

	maternity_types = leave_types_for("maternity")
	if maternity_types:
		open_maternity = frappe.db.exists(
			"Leave Application",
			{
				"employee": doc.name,
				"leave_type": ("in", maternity_types),
				"docstatus": 1,
				"status": "Approved",
				"from_date": ("<=", relieving),
				"to_date": (">=", relieving),
			},
		)
		if open_maternity and not cint(doc.get("labor_allow_maternity_exit")):
			frappe.throw(
				_(
					"لا يجوز إنهاء عمل المرأة أثناء إجازة الأمومة إلا لسبب لا يتصل بالحمل أو الوضع أو الرضاعة (المادة 25)."
				)
			)


def probation_end_date(start_date, working_days=None):
	settings = get_settings()
	working_days = cint(working_days or settings.probation_working_days)
	# Approximate calendar span: 30 working days is about 6 weeks with Fri/Sat weekend.
	return add_days(getdate(start_date), int(working_days * 1.4))
