import io
import json
import os
import plistlib
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from http.client import BadStatusLine, InvalidURL
from pathlib import Path
from urllib.error import URLError
from unittest.mock import MagicMock, patch

from aistudio_credit_keeper.cli import main
from aistudio_credit_keeper.notify import send_desktop, send_webhook
from aistudio_credit_keeper.schedule import render_schedule


class CliTests(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.data_dir = Path(directory.name)

    def invoke(self, *args):
        stdout, stderr = io.StringIO(), io.StringIO()
        with redirect_stdout(stdout), redirect_stderr(stderr):
            code = main(["--data-dir", str(self.data_dir), *args])
        return code, stdout.getvalue(), stderr.getvalue()

    def test_workflow_and_strict_unclaimed_exit_code(self):
        self.assertEqual(self.invoke("init", "--plan", "ultra-20x")[0], 0)
        code, output, _ = self.invoke("status", "--strict", "--today", "2025-02-01", "--json")
        self.assertEqual(code, 2)
        self.assertFalse(json.loads(output)["claimed"])
        code, output, _ = self.invoke("record", "--date", "2024-02-29")
        self.assertEqual(code, 0)
        self.assertIn("2025-02-28", output)
        code, output, _ = self.invoke(
            "status", "--today", "2025-02-01", "--month", "2024-02", "--json", "--strict"
        )
        self.assertEqual(code, 0)
        status = json.loads(output)
        self.assertTrue(status["claimed"])
        self.assertEqual(status["active_total"], "100.00")
        self.assertEqual(status["expiring_soon"][0]["days_left"], 27)
        code, output, _ = self.invoke("ledger", "--all", "--json")
        self.assertEqual(code, 0)
        self.assertEqual(json.loads(output)[0]["status"], "expired")
        self.assertEqual(json.loads(self.invoke("ledger", "--active", "--json")[1]), [])

    def test_open_without_browser_is_exact_url(self):
        with patch("aistudio_credit_keeper.cli.open_claim_page") as launch:
            for target_args, url in (
                ((), "https://me.developers.google.com/benefits"),
                (("--target", "billing"), "https://aistudio.google.com/billing"),
                (("--target", "home"), "https://aistudio.google.com/"),
                (("--target", "program"), "https://developers.google.com/program"),
            ):
                with self.subTest(target_args=target_args):
                    code, output, _ = self.invoke("open", "--no-browser", *target_args)
                    self.assertEqual((code, output), (0, url + "\n"))
        launch.assert_not_called()

    def test_check_uses_selected_target_for_inspection_opening_and_reminders(self):
        self.assertEqual(self.invoke("init")[0], 0)
        endpoint = "http://127.0.0.1:9222"
        cdp_status = {"status": "setup_required", "signals": ["join the program"], "balance_hint": None}
        with (
            patch("aistudio_credit_keeper.cli.inspect_via_cdp", return_value=cdp_status) as inspect,
            patch("aistudio_credit_keeper.cli.open_claim_page", return_value=True) as launch,
            patch("aistudio_credit_keeper.cli.send_desktop") as desktop,
            patch.dict(os.environ, {"AISTUDIO_WEBHOOK_URL": ""}),
        ):
            code, output, errors = self.invoke(
                "check", "--target", "program", "--json", "--notify", "--open-if-unclaimed", "--cdp-url", endpoint
            )
        self.assertEqual((code, errors), (0, ""))
        self.assertEqual(json.loads(output)["browser"], cdp_status)
        self.assertTrue(json.loads(output)["opened"])
        inspect.assert_called_once_with(endpoint, "https://developers.google.com/program")
        launch.assert_called_once_with("program")
        self.assertIn("https://developers.google.com/program", desktop.call_args.args[1])

    def test_check_keeps_local_status_and_uses_requested_reminder_channels(self):
        self.invoke("init")
        cdp_status = {"status": "claimed", "signals": ["already claimed"], "balance_hint": None}
        with (
            patch("aistudio_credit_keeper.cli.inspect_via_cdp", return_value=cdp_status) as inspect,
            patch("aistudio_credit_keeper.cli.send_desktop") as desktop,
            patch("aistudio_credit_keeper.cli.send_webhook") as webhook,
            patch("aistudio_credit_keeper.cli.open_claim_page", return_value=True) as launch,
            patch.dict(os.environ, {"AISTUDIO_WEBHOOK_URL": "https://example.com/reminder"}),
        ):
            code, output, errors = self.invoke(
                "check", "--notify", "--json", "--open-if-unclaimed", "--cdp-url", "http://127.0.0.1:9222"
            )
        self.assertEqual((code, errors), (0, ""))
        status = json.loads(output)
        self.assertFalse(status["claimed"])
        self.assertEqual(status["browser"]["status"], "claimed")
        self.assertEqual(status["notifications"], {"desktop": "sent", "webhook": "sent"})
        self.assertFalse(status["opened"])
        self.assertEqual(json.loads(self.invoke("ledger", "--json")[1]), [])
        inspect.assert_called_once_with("http://127.0.0.1:9222", "https://me.developers.google.com/benefits")
        launch.assert_not_called()
        desktop.assert_called_once()
        self.assertIn("https://me.developers.google.com/benefits", desktop.call_args.args[1])
        self.assertEqual(webhook.call_args.args[0], "https://example.com/reminder")
        self.assertIn("https://me.developers.google.com/benefits", webhook.call_args.args[1]["text"])

    def test_notification_failures_are_reported_without_echoing_url(self):
        self.invoke("init")
        path = "/private-fixture"
        for exception in (URLError, InvalidURL, BadStatusLine):
            with self.subTest(exception=exception.__name__):
                with patch("aistudio_credit_keeper.notify.urlopen", side_effect=exception(path)):
                    code, output, errors = self.invoke(
                        "check", "--json", "--webhook-url", "https://example.com" + path
                    )
                self.assertEqual(code, 1)
                self.assertEqual(json.loads(output)["notifications"]["webhook"], "failed")
                self.assertIn("Webhook delivery failed", errors)
                self.assertNotIn(path, output + errors)

    def test_claimed_month_without_expiring_grants_stays_quiet(self):
        self.invoke("init")
        self.invoke("record")
        with patch("aistudio_credit_keeper.cli.send_desktop") as desktop:
            code, output, _ = self.invoke("check", "--notify", "--json")
        self.assertEqual(code, 0)
        self.assertEqual(json.loads(output)["notifications"], {})
        desktop.assert_not_called()

    def test_scheduling_escapes_local_paths_and_matches_static_workflow(self):
        executable = "/path with spaces/python"
        directory = "/path with spaces/ledger%backup"
        rendered = render_schedule("launchd", 9, 5, 2, executable, directory)
        plist = plistlib.loads(rendered.encode())
        self.assertEqual(plist["StartCalendarInterval"], {"Day": 2, "Hour": 9, "Minute": 5})
        self.assertEqual(plist["ProgramArguments"], [
            executable, "-m", "aistudio_credit_keeper", "--data-dir", directory, "check", "--notify"
        ])
        cron = render_schedule("cron", 9, 5, 2, executable, directory)
        self.assertIn("5 9 2 * * ", cron)
        self.assertIn(r"/path with spaces/ledger\%backup", cron)
        workflow = Path(__file__).resolve().parents[1] / "templates/github-actions-reminder.yml"
        rendered_workflow = render_schedule("github-actions", 9, 0, 1)
        self.assertIn("https://me.developers.google.com/benefits", rendered_workflow)
        self.assertEqual(rendered_workflow, workflow.read_text(encoding="utf-8"))

    @patch("aistudio_credit_keeper.notify.subprocess.run")
    def test_desktop_passes_title_and_text_as_arguments(self, run):
        send_desktop('A "title"', "hello\nworld", platform="darwin")
        args = run.call_args.args[0]
        self.assertEqual(args[0], "osascript")
        self.assertEqual(args[-2:], ['A "title"', "hello\nworld"])
        self.assertNotIn("hello", args[2])
        send_desktop("-title", "message", platform="linux")
        self.assertEqual(run.call_args.args[0], ["notify-send", "--", "-title", "message"])

    @patch("aistudio_credit_keeper.notify.urlopen")
    def test_webhook_uses_json_and_provider_payloads(self, urlopen):
        for url, expected in (
            ("https://example.com/reminder", {"text": "Body", "title": "Title", "status": "unclaimed"}),
            ("https://discord.com/api/webhooks/demo", {"content": "Body"}),
            ("https://example.ntfy.sh/topic", {"text": "Body", "title": "Title", "status": "unclaimed"}),
            ("https://ntfy.sh/topic", {"topic": "topic", "message": "Body", "title": "Title"}),
            ("https://hooks.slack.com/services/demo", {"text": "Body"}),
            ("https://open.feishu.cn/open-apis/bot/v2/hook/demo", {"msg_type": "text", "content": {"text": "Body"}}),
            ("https://oapi.dingtalk.com/robot/send", {"msgtype": "text", "text": {"content": "Body"}}),
        ):
            with self.subTest(url=url):
                urlopen.return_value.__enter__.return_value = MagicMock(
                    **{"read.return_value": b'{"code": 0, "errcode": 0}'}
                )
                send_webhook(url, {"text": "Body", "title": "Title", "status": "unclaimed"})
                request = urlopen.call_args.args[0]
                self.assertEqual(request.get_method(), "POST")
                self.assertEqual(request.get_header("Content-type"), "application/json")
                self.assertEqual(json.loads(request.data), expected)
