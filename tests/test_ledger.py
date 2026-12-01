import json
import tempfile
import unittest
from datetime import date
from decimal import Decimal
from pathlib import Path
from unittest.mock import patch

from aistudio_credit_keeper.ledger import Claim, Config, Ledger, expiry_date, ledger_path


class LedgerTests(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.path = Path(directory.name) / "ledger.json"

    def test_presets_and_decimal_validation(self):
        for plan, amount in {"pro": 10, "ultra-5x": 40, "ultra-20x": 100}.items():
            self.assertEqual(Config.for_plan(plan).amount, Decimal(amount))
        self.assertEqual(Config.for_plan("custom", "8.95").amount, Decimal("8.95"))
        for amount in (None, "NaN", "Infinity", "-10", "1.005", "0"):
            with self.subTest(amount=amount), self.assertRaises(ValueError):
                Config.for_plan("custom", amount)

    def test_calendar_expiration_and_status_boundaries(self):
        self.assertEqual(expiry_date(date(2024, 2, 29)), date(2025, 2, 28))
        claim = Claim("2024-02", date(2024, 2, 29), Decimal("10"))
        self.assertEqual(claim.state(date(2025, 1, 28), 30), "active")
        self.assertEqual(claim.state(date(2025, 1, 29), 30), "expiring-soon")
        self.assertEqual(claim.state(date(2025, 2, 27), 30), "expiring-soon")
        self.assertEqual(claim.state(date(2025, 2, 28), 30), "expired")

    def test_as_of_totals_ignore_expired_and_future_claims(self):
        ledger = Ledger(
            Config.for_plan("pro", renewal_day=31),
            [
                Claim("2024-02", date(2024, 2, 29), Decimal("100")),
                Claim("2024-03", date(2024, 3, 28), Decimal("40")),
                Claim("2025-02", date(2025, 2, 27), Decimal("10")),
                Claim("2025-03", date(2025, 3, 1), Decimal("10")),
            ],
        )
        summary = ledger.summary("2025-02", date(2025, 2, 28))
        self.assertTrue(summary["claimed"])
        self.assertEqual(summary["renewal_date"], "2025-02-28")
        self.assertEqual(summary["active_total"], "50.00")
        self.assertEqual([row["month"] for row in summary["expiring_soon"]], ["2024-03"])
        self.assertFalse(ledger.summary("2025-03", date(2025, 2, 28))["claimed"])

    def test_updates_preserve_claims_and_duplicate_months_are_rejected(self):
        Ledger.initialize(self.path, Config.for_plan("pro"))
        claim = Claim("2025-01", date(2025, 2, 1), Decimal("10"), "late claim")
        Ledger.record(self.path, claim.month, claim.issued_on, claim.amount, claim.note)
        Ledger.initialize(self.path, Config.for_plan("ultra-5x"))
        ledger = Ledger.load(self.path)
        self.assertEqual(ledger.claims, [claim])
        self.assertEqual(ledger.config.amount, Decimal("40"))
        with self.assertRaisesRegex(ValueError, "already recorded"):
            Ledger.record(self.path, claim.month, claim.issued_on, Decimal("40"))
        self.assertEqual(Ledger.load(self.path).claims, [claim])

    def test_malformed_ledger_is_preserved(self):
        self.path.write_text(json.dumps({"config": {}}), encoding="utf-8")
        original = self.path.read_bytes()
        with self.assertRaisesRegex(ValueError, "Invalid ledger"):
            Ledger.initialize(self.path, Config.for_plan("pro"))
        self.assertEqual(self.path.read_bytes(), original)

    def test_record_before_init_creates_no_files_or_directories(self):
        for path in (self.path, self.path.parent / "missing" / "ledger.json"):
            with self.subTest(path=path):
                with self.assertRaises(FileNotFoundError):
                    Ledger.record(path, "2025-01", date(2025, 1, 1))
                self.assertEqual(list(self.path.parent.iterdir()), [])

    def test_failed_replace_leaves_previous_ledger_intact(self):
        Ledger.initialize(self.path, Config.for_plan("pro"))
        original = self.path.read_bytes()
        with patch("aistudio_credit_keeper.ledger.os.replace", side_effect=OSError):
            with self.assertRaises(OSError):
                Ledger.initialize(self.path, Config.for_plan("ultra-5x"))
        self.assertEqual(self.path.read_bytes(), original)
        self.assertEqual({p.name for p in self.path.parent.iterdir()}, {"ledger.json", ".ledger.lock"})

    def test_data_directory_precedence(self):
        with patch.dict("os.environ", {"AISTUDIO_CREDIT_KEEPER_DIR": "alternate"}):
            self.assertEqual(ledger_path(), Path("alternate/ledger.json"))
            self.assertEqual(ledger_path("explicit"), Path("explicit/ledger.json"))
