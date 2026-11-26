"""Tax of one invoice line, in the shape the ZATCA XML builders read.

The builders call get_tax_for_item(json, item_code) and read the tax percentage, so this module hands them
`{"<item_code>": [rate, amount]}` for one line.

Frappe 15 kept that JSON on the first tax row (`taxes[0].item_wise_tax_detail`). Frappe 16 replaced it with the
child table `item_wise_tax_details` (ERPNext v16 migration guide, "Item Wise Tax Detail"): one row per item row and
tax row, linked by `item_row` (the Sales/POS Invoice Item name) and `tax_row` (the tax row name). Rows with no tax are
not stored, so a zero rated line has no row.
"""

import json

import frappe


def get_tax_wise_detail(invoice_doc, single_item):
    """Item wise tax JSON of the first tax row, for the line `single_item` of `invoice_doc`."""
    if int(frappe.__version__.split(".", 1)[0]) >= 16:
        return _item_wise_tax_from_table(invoice_doc, single_item)
    return invoice_doc.taxes[0].item_wise_tax_detail


def _item_wise_tax_from_table(invoice_doc, single_item):
    taxes = invoice_doc.get("taxes") or []
    first_tax_row = taxes[0].name if taxes else None

    for row in invoice_doc.get("item_wise_tax_details") or []:
        if row.item_row != single_item.name:
            continue
        if first_tax_row and row.tax_row != first_tax_row:
            continue
        return json.dumps({single_item.item_code: [float(f"{row.rate:.1f}"), float(row.amount)]})

    # no row for this line: it carries no tax. get_tax_for_item reads a missing item as [0, 0].
    return json.dumps({})
