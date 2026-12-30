frappe.ui.form.on("Employment Contract", {
	refresh(frm) {
		if (!frm.doc.probation_period) {
			frm.set_value("probation_period", 30);
		}
	},
	contract_type(frm) {
		frm.toggle_display("labor_renewal_count", frm.doc.contract_type === "محدد المدة");
	},
});
