import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import add_months, cint, getdate

from lib_labor_law.services.employee import is_female
from lib_labor_law.services.settings import get_settings, is_enabled


class NursingPermission(Document):
	def validate(self):
		if not is_enabled():
			return
		settings = get_settings()
		employee = frappe.get_cached_doc("Employee", self.employee)
		if not is_female(employee):
			frappe.throw(_("إذن الرضاعة مقرر للمرأة العاملة وفق المادة 25."))
		childbirth = self.childbirth_date or employee.get("labor_last_childbirth_date")
		if not childbirth:
			frappe.throw(_("حدد تاريخ الوضع لاحتساب مدة الثمانية عشر شهرًا."))
		self.childbirth_date = childbirth
		limit = add_months(getdate(childbirth), cint(settings.nursing_months))
		if getdate(self.permission_date) > getdate(limit):
			frappe.throw(_("انتهت مدة استحقاق ساعة الرضاعة بعد ثمانية عشر شهرًا من تاريخ الوضع."))
		if cint(self.minutes) < cint(settings.nursing_daily_minutes):
			frappe.throw(
				_("مجموع فترات الرضاعة لا يقل عن {0} دقيقة يوميًا وفق المادة 25.").format(
					cint(settings.nursing_daily_minutes)
				)
			)
