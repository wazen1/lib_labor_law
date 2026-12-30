frappe.ui.form.on("Employee", {
	refresh(frm) {
		if (frm.doc.labor_annual_entitlement) {
			frm.dashboard.set_headline_alert(
				__("الاستحقاق السنوي وفق المادة 30: {0} يومًا", [frm.doc.labor_annual_entitlement])
			);
		}
	},
	labor_is_libyan(frm) {
		frm.toggle_reqd("libyan_national_id", cint(frm.doc.labor_is_libyan));
		frm.toggle_reqd("labor_work_permit_no", !cint(frm.doc.labor_is_libyan));
	},
});
