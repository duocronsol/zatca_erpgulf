"""Fill custom_company_country on existing invoices (merge of ERPGulf main, 2026-11).

ERPGulf added custom_company_country (fetched from the company's country) to Sales, Purchase and POS Invoice. It is
filled only when an invoice is saved, so it is empty on every existing invoice. It is read by the Number Cards
"Not Submitted" and "Not Submitted This Month", by the ZATCA menu items of a submitted invoice, and by the draft
forms, which fill it when a draft is opened (the draft would then show "Not Saved").

Every check compares it with "Saudi Arabia", so an empty value already means "not Saudi". The patch fills it for
the invoices of Saudi companies and for all drafts, and leaves the other submitted invoices (7.8 million Purchase
Invoices on the client's site) as they are. Migrate syncs fixtures after the patches, so the patch first creates
the field from the app's fixture when it is missing. A second run changes nothing.
"""

import json

import frappe

DOCTYPES = ("Sales Invoice", "Purchase Invoice", "POS Invoice")
FIELD = "custom_company_country"


def execute():
	create_missing_fields()
	saudi = frappe.get_all("Company", filters={"country": "Saudi Arabia"}, pluck="name") or [""]
	for doctype in DOCTYPES:
		if not frappe.db.has_column(doctype, FIELD):
			continue
		for condition, values in (("doc.company in %(saudi)s", {"saudi": saudi}), ("doc.docstatus = 0", {})):
			frappe.db.sql(
				f"""update `tab{doctype}` doc join `tabCompany` company on company.name = doc.company
				set doc.`{FIELD}` = company.country
				where ifnull(doc.`{FIELD}`, '') = '' and ifnull(company.country, '') != '' and {condition}""",
				values,
			)


def create_missing_fields():
	with open(frappe.get_app_path("zatca_erpgulf", "fixtures", "custom_field.json")) as f:
		fields = [df for df in json.load(f) if df.get("fieldname") == FIELD and df.get("dt") in DOCTYPES]
	for df in fields:
		if not frappe.db.exists("Custom Field", {"dt": df["dt"], "fieldname": FIELD}):
			frappe.get_doc(dict(df, doctype="Custom Field")).insert(ignore_permissions=True)
