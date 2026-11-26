import inspect

from frappe.tests import UnitTestCase

from zatca_erpgulf import hooks
from zatca_erpgulf.zatca_erpgulf import pos_sign, sign_invoice

HANDLERS = {
    "Sales Invoice": sign_invoice.zatca_background_on_submit,
    "POS Invoice": pos_sign.zatca_background_on_submit,
}


class TestSubmitHandlers(UnitTestCase):
    def test_the_handlers_are_the_ones_registered_in_hooks(self):
        for doctype, handler in HANDLERS.items():
            registered = hooks.doc_events[doctype]["on_submit"]
            registered = registered if isinstance(registered, list) else [registered]
            self.assertIn(f"{handler.__module__}.{handler.__name__}", registered)

    def test_the_handlers_do_not_commit(self):
        # Frappe 16 ignores db.commit() inside a hooks.py doc_events handler and logs a warning.
        for doctype, handler in HANDLERS.items():
            self.assertNotIn("db.commit()", inspect.getsource(handler), doctype)

    def test_the_zatca_job_starts_only_after_the_submit_is_committed(self):
        # Without this the job can read the invoice before the submit is saved, and it also runs
        # for a submit that is rolled back afterwards.
        for doctype, handler in HANDLERS.items():
            source = inspect.getsource(handler)
            self.assertIn("frappe.enqueue(", source, doctype)
            self.assertIn("enqueue_after_commit=True", source, doctype)

    def test_the_app_links_use_desk_not_app(self):
        self.assertTrue(hooks.app_home.startswith("/desk/"))
        for entry in hooks.add_to_apps_screen:
            self.assertTrue(entry["route"].startswith("/desk/"))


class TestReturnValidationOverride(UnitTestCase):
    def test_erpnexts_return_validation_is_wrapped_not_replaced(self):
        from unittest.mock import patch

        from erpnext.controllers import sales_and_purchase_return as spr

        import zatca_erpgulf.overrides.return_validation as override

        # hooks.py imports the override, so every process that loads the hooks has it
        self.assertIs(spr.validate_returned_items, override.custom_validate_returned_items)

        skipped = type("Doc", (), {"doctype": "Sales Invoice", "is_return": 1, "get": lambda self, key: 1})()
        with patch.object(override, "_original_validate_returned_items") as original:
            override.custom_validate_returned_items(skipped)
            original.assert_not_called()

            other = type("Doc", (), {"doctype": "Sales Invoice", "is_return": 1, "get": lambda self, key: 0})()
            override.custom_validate_returned_items(other)
            original.assert_called_once_with(other)
