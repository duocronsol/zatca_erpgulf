"""The ZATCA path stores the invoice hash (PIH) and the public key without saving the whole document.

Saving a Company runs its hooks. In v16, HRMS saves every Expense Claim Type when a Company is saved
(set_expense_claim_type_accounts), so a bad row in an unrelated Expense Claim Type stopped the signing of every
Saudi invoice, and the hash of an invoice ZATCA had already accepted could not be stored.
"""

import pathlib
import re

from frappe.tests import UnitTestCase

APP = pathlib.Path(__file__).parent
ASSIGNMENT = re.compile(r"^\s*\w+\.(custom_pih|custom_public_key)\s*=", re.MULTILINE)


class TestStoreFieldsWithoutSave(UnitTestCase):
	def test_the_hash_and_the_public_key_are_written_with_db_set(self):
		offenders = []
		for path in sorted(APP.glob("*.py")):
			text = path.read_text()
			offenders += [f"{path.name}:{text.count(chr(10), 0, m.start()) + 1}" for m in ASSIGNMENT.finditer(text)]
		self.assertEqual(offenders, [])
