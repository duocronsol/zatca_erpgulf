import json
from types import SimpleNamespace
from unittest.mock import patch

from frappe.tests import UnitTestCase

from zatca_erpgulf.zatca_erpgulf import item_wise_tax
from zatca_erpgulf.zatca_erpgulf.xml_tax_data import get_tax_for_item


def line(name, item_code):
    return SimpleNamespace(name=name, item_code=item_code)


def tax_row(item_row, tax_row, rate, amount):
    return SimpleNamespace(item_row=item_row, tax_row=tax_row, rate=rate, amount=amount)


def invoice(items, details, taxes=("TAX-1",)):
    """A document with the child tables Frappe 16 fills: `item_wise_tax_details` and `taxes`."""
    doc = SimpleNamespace(
        items=items,
        item_wise_tax_details=details,
        taxes=[SimpleNamespace(name=name, item_wise_tax_detail='{"OLD": [1, 1]}') for name in taxes],
    )
    doc.get = lambda fieldname: getattr(doc, fieldname, None)
    return doc


def percent_and_amount(doc, single_item):
    amount, percent = get_tax_for_item(item_wise_tax.get_tax_wise_detail(doc, single_item), single_item.item_code)
    return percent, amount


@patch.object(item_wise_tax.frappe, "__version__", "16.61.0")
class TestItemWiseTaxFrappe16(UnitTestCase):
    def test_each_line_gets_the_tax_of_its_own_row(self):
        milk, rice = line("r1", "MILK"), line("r2", "RICE")
        doc = invoice(
            [milk, rice],
            [tax_row("r1", "TAX-1", 15, 25.88), tax_row("r2", "TAX-1", 5, 3.0)],
        )

        self.assertEqual(percent_and_amount(doc, milk), (15.0, 25.88))
        self.assertEqual(percent_and_amount(doc, rice), (5.0, 3.0))

    def test_a_zero_rated_line_has_no_row_and_stays_at_zero(self):
        # Frappe 16 stores no row for a line without tax. Reading row 0 for every line gave this line 15 %.
        taxed, zero_rated = line("r1", "MILK"), line("r2", "EXPORT")
        doc = invoice([taxed, zero_rated], [tax_row("r1", "TAX-1", 15, 25.88)])

        self.assertEqual(percent_and_amount(doc, taxed)[0], 15.0)
        self.assertEqual(percent_and_amount(doc, zero_rated), (0, 0))

    def test_an_invoice_without_any_row_has_no_tax(self):
        only_line = line("r1", "EXPORT")
        doc = invoice([only_line], [])

        self.assertEqual(percent_and_amount(doc, only_line), (0, 0))

    def test_only_the_first_tax_row_counts_as_on_frappe_15(self):
        milk = line("r1", "MILK")
        doc = invoice(
            [milk],
            [tax_row("r1", "TAX-2", 2.5, 1.0), tax_row("r1", "TAX-1", 15, 25.88)],
            taxes=("TAX-1", "TAX-2"),
        )

        self.assertEqual(percent_and_amount(doc, milk)[0], 15.0)

    def test_the_same_item_code_on_two_rows_is_told_apart_by_the_row(self):
        first, second = line("r1", "MILK"), line("r2", "MILK")
        doc = invoice([first, second], [tax_row("r1", "TAX-1", 15, 2.0), tax_row("r2", "TAX-1", 5, 1.0)])

        self.assertEqual(percent_and_amount(doc, first)[0], 15.0)
        self.assertEqual(percent_and_amount(doc, second)[0], 5.0)

    def test_the_rate_is_rounded_to_one_decimal_like_before(self):
        milk = line("r1", "MILK")
        doc = invoice([milk], [tax_row("r1", "TAX-1", 14.96, 1.0)])

        self.assertEqual(percent_and_amount(doc, milk)[0], 15.0)


@patch.object(item_wise_tax.frappe, "__version__", "15.69.2")
class TestItemWiseTaxFrappe15(UnitTestCase):
    def test_the_json_of_the_first_tax_row_is_returned_unchanged(self):
        milk = line("r1", "MILK")
        doc = invoice([milk], [])

        self.assertEqual(json.loads(item_wise_tax.get_tax_wise_detail(doc, milk)), {"OLD": [1, 1]})
