"""Deduction-cap rules from Article 50."""

import frappe
from frappe import _
from frappe.utils import flt

from lib_labor_law.services.settings import get_settings, is_enabled

LOAN_HINTS = ("سلف", "قرض", "loan", "advance")
STATUTORY_HINTS = ("ضمان", "تضامن", "ضريب", "تأمين", "tax", "insurance")


def _is_loan_deduction(component_name):
	name = (component_name or "").lower()
	if any(hint in name for hint in STATUTORY_HINTS):
		return False
	return any(hint in name for hint in LOAN_HINTS)


def validate_salary_slip(doc, method=None):
	if not is_enabled():
		return
	settings = get_settings()
	gross = flt(doc.gross_pay)
	if gross <= 0:
		return
	loan_total = 0
	for row in doc.deductions or []:
		if _is_loan_deduction(row.salary_component):
			loan_total += flt(row.amount)
	cap = gross * flt(settings.deduction_cap_ratio)
	if loan_total - cap > 0.001:
		frappe.throw(
			_(
				"اقتطاع السلف والقروض ({0}) يتجاوز ربع المرتب ({1}) وفق المادة 50."
			).format(loan_total, cap)
		)
