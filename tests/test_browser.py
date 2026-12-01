import sys
import unittest
from unittest.mock import MagicMock, patch

from aistudio_credit_keeper.browser import PAGES, classify_page_text, inspect_via_cdp, open_claim_page


class BrowserTests(unittest.TestCase):
    def test_classification_uses_claim_and_login_signals(self):
        cases = (
            ("Monthly credits already claimed. Claim credits", "claimed"),
            ("Monthly credits claimed", "claimed"),
            ("No credits claimed yet", "unknown"),
            ("No monthly credits claimed yet. Claim your monthly credits", "claimable"),
            ("Developer Program\nClaim your monthly credits", "claimable"),
            ("Claim your $10 credit", "claimable"),
            ("Sign in to Google AI Studio to continue", "login_required"),
            ("Exercise credits and prices. Sign in", "unknown"),
            ("Your next claim will be available later", "unknown"),
        )
        for text, status in cases:
            with self.subTest(status=status):
                result = classify_page_text(text)
                self.assertEqual(result["status"], status)
                self.assertEqual(bool(result["signals"]), status != "unknown")

    def test_balance_hint_excludes_unlabeled_prices(self):
        self.assertIsNone(classify_page_text("Plan cost: $40.00")["balance_hint"])
        self.assertEqual(
            classify_page_text("Available balance\nUS$1,200.50")["balance_hint"],
            "$1,200.50",
        )

    @patch("aistudio_credit_keeper.browser.webbrowser.open", return_value=True)
    def test_open_uses_only_selected_official_page(self, launch):
        self.assertTrue(open_claim_page("billing"))
        launch.assert_called_once_with(PAGES["billing"])

    def test_missing_playwright_has_install_hint(self):
        with patch.dict(sys.modules, {"playwright.sync_api": None}):
            result = inspect_via_cdp("http://127.0.0.1:9222", PAGES["billing"])
        self.assertEqual(result["status"], "unknown")
        self.assertIn('pip install -e ".[browser]"', result["hint"])

    def test_unreachable_cdp_redacts_underlying_exception(self):
        module = MagicMock()
        runtime = module.sync_playwright.return_value.__enter__.return_value
        runtime.chromium.connect_over_cdp.side_effect = RuntimeError("private connection details")
        with patch.dict(sys.modules, {"playwright.sync_api": module}):
            result = inspect_via_cdp("http://127.0.0.1:9222", PAGES["billing"], 250)
        self.assertEqual(result["status"], "unknown")
        self.assertIn("Chrome", result["hint"])
        self.assertNotIn("private connection details", str(result))
        runtime.chromium.connect_over_cdp.assert_called_once_with("http://127.0.0.1:9222", timeout=250)

    def test_inspection_uses_existing_tab_without_closing_it(self):
        module = MagicMock()
        runtime = module.sync_playwright.return_value.__enter__.return_value
        browser = runtime.chromium.connect_over_cdp.return_value
        context = MagicMock()
        browser.contexts = [context]
        page = MagicMock(url=PAGES["billing"])
        context.pages = [page]
        page.locator.return_value.inner_text.return_value = "Claim your monthly credits"
        with patch.dict(sys.modules, {"playwright.sync_api": module}):
            self.assertEqual(inspect_via_cdp("http://127.0.0.1:9222", PAGES["billing"])["status"], "claimable")
        page.goto.assert_not_called()
        page.close.assert_not_called()
        browser.close.assert_not_called()
        context.new_page.assert_not_called()

    def test_temporary_tab_for_google_sign_in_never_reads_the_page(self):
        module = MagicMock()
        runtime = module.sync_playwright.return_value.__enter__.return_value
        browser = runtime.chromium.connect_over_cdp.return_value
        context = MagicMock(pages=[])
        browser.contexts = [context]
        page = context.new_page.return_value
        page.url = "https://accounts.google.com/signin"
        with patch.dict(sys.modules, {"playwright.sync_api": module}):
            result = inspect_via_cdp("http://127.0.0.1:9222", PAGES["billing"])
        self.assertEqual(result["status"], "login_required")
        page.goto.assert_called_once_with(PAGES["billing"], wait_until="domcontentloaded", timeout=5000)
        page.locator.assert_not_called()
        page.close.assert_called_once()
        browser.close.assert_not_called()
