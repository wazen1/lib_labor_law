frappe.ui.form.on("Leave Application", {
	refresh(frm) {
		frm.trigger("toggle_labor_fields");
	},
	leave_type(frm) {
		frm.trigger("toggle_labor_fields");
	},
	toggle_labor_fields(frm) {
		const maternity = frm.doc.leave_type === "إجازة وضع (الأمومة)";
		const sick = ["الإجازة المرضية", "إجازة مرضية"].includes(frm.doc.leave_type);
		frm.toggle_display("labor_multiple_birth", maternity);
		frm.toggle_display("labor_medical_committee", sick);
	},
});
