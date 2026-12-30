import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import cint, get_datetime, time_diff_in_hours


class WorkAccidentReport(Document):
	def validate(self):
		if not cint(self.caused_death_or_disability):
			return
		if not self.reported_to_employment_office_on:
			frappe.throw(_("أبلغ مكتب التشغيل خلال 48 ساعة إذا نتج عن الحادث وفاة أو عجز عن العمل (المادة 40)."))
		hours = time_diff_in_hours(self.reported_to_employment_office_on, self.accident_datetime)
		if hours > 48:
			frappe.throw(_("تجاوز إبلاغ مكتب التشغيل مهلة الثماني والأربعين ساعة المنصوص عليها في المادة 40."))
		if get_datetime(self.reported_to_employment_office_on) < get_datetime(self.accident_datetime):
			frappe.throw(_("تاريخ الإبلاغ لا يجوز أن يسبق وقت الحادث."))
