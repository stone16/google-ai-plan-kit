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
        self.assertIsNone(classify_page_text("$10/month")["balance_hint"])
        self.assertIsNone(classify_page_text("$10.000")["balance_hint"])
        self.assertEqual(
            classify_page_text("Available balance\nUS$1,200.50")["balance_hint"],
            "$1,200.50",
        )

    def test_eligible_gcp_credits_balance(self):
        for amount in ("$0", "$100", "$1,200.50"):
            with self.subTest(amount=amount):
                result = classify_page_text(f"{amount} eligible GCP credits")
                self.assertEqual(result["balance_hint"], amount)

    def test_setup_required_signals(self):
        for phrase in (
            "Prepay billing is required for this account",
            "Set up prepay",
            "Link your Google AI Pro or Ultra plan",
            "Join the program",
            "First set up a Google Cloud billing account",
            "No billing accounts available",
            "Create Google Cloud Billing Account",
        ):
            with self.subTest(phrase=phrase):
                result = classify_page_text(f"{phrase}. Claim your monthly credits.")
                self.assertEqual(result["status"], "setup_required")
                self.assertEqual(result["signals"], [phrase.casefold()])

    def test_benefits_card_requires_billing_before_it_is_claimable(self):
        result = classify_page_text(
            "$100 monthly Gen AI & Cloud credits\nAction Required\n"
            "First set up a Google Cloud billing account\n"
            "Create Google Cloud Billing Account\nNo billing accounts available"
        )
        self.assertEqual(result["status"], "setup_required")
        self.assertEqual(result["balance_hint"], "$100")

    def test_benefits_card_without_billing_prompt_is_claimable(self):
        for amount in ("$10", "$40", "$100"):
            with self.subTest(amount=amount):
                result = classify_page_text(f"{amount} monthly Gen AI & Cloud credits")
                self.assertEqual(result["status"], "claimable")
                self.assertEqual(result["balance_hint"], amount)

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
        page = MagicMock(url="https://aistudio.google.com/u/1/billing")
        context.pages = [page]
        page.locator.return_value.inner_text.return_value = "Claim your monthly credits"
        with patch.dict(sys.modules, {"playwright.sync_api": module}):
            self.assertEqual(inspect_via_cdp("http://127.0.0.1:9222", PAGES["billing"])["status"], "claimable")
        page.goto.assert_not_called()
        page.close.assert_not_called()
        browser.close.assert_not_called()
        context.new_page.assert_not_called()

    def test_temporary_tab_for_onboarding_uses_url_instead_of_body(self):
        module = MagicMock()
        runtime = module.sync_playwright.return_value.__enter__.return_value
        browser = runtime.chromium.connect_over_cdp.return_value
        context = MagicMock(pages=[])
        browser.contexts = [context]
        page = context.new_page.return_value
        page.url = "https://aistudio.google.com/u/1/onboarding"
        page.locator.return_value.inner_text.return_value = "Skip to main content"
        with patch.dict(sys.modules, {"playwright.sync_api": module}):
            result = inspect_via_cdp("http://127.0.0.1:9222", PAGES["billing"])
        self.assertEqual(result["status"], "setup_required")
        self.assertTrue(result["signals"])
        page.locator.assert_not_called()
        page.close.assert_called_once()

    def test_inspection_accepts_the_developer_program_page(self):
        module = MagicMock()
        runtime = module.sync_playwright.return_value.__enter__.return_value
        browser = runtime.chromium.connect_over_cdp.return_value
        url = "https://developers.google.com/program"
        page = MagicMock(url=url)
        page.locator.return_value.inner_text.return_value = "Join the program"
        context = MagicMock(pages=[page])
        browser.contexts = [context]
        with patch.dict(sys.modules, {"playwright.sync_api": module}):
            result = inspect_via_cdp("http://127.0.0.1:9222", url)
        self.assertEqual(result["status"], "setup_required")
        context.new_page.assert_not_called()

    def test_inspection_accepts_the_benefits_page_with_billing_ready(self):
        module = MagicMock()
        runtime = module.sync_playwright.return_value.__enter__.return_value
        browser = runtime.chromium.connect_over_cdp.return_value
        url = "https://me.developers.google.com/benefits"
        page = MagicMock(url=url + "/?hl=en")
        page.locator.return_value.inner_text.return_value = (
            "$100 monthly Gen AI & Cloud credits\nEXPIRING ON: DEC 1, 2027\n"
            "Always use this billing account\nApply"
        )
        context = MagicMock(pages=[page])
        browser.contexts = [context]
        with patch.dict(sys.modules, {"playwright.sync_api": module}):
            result = inspect_via_cdp("http://127.0.0.1:9222", url)
        self.assertEqual(result["status"], "claimable")
        self.assertEqual(result["balance_hint"], "$100")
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
