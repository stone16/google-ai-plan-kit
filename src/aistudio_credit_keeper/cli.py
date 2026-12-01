import argparse
import json
import os
import sys
from datetime import date

from . import __version__
from .browser import DEFAULT_TARGET, PAGES, inspect_via_cdp, open_claim_page
from .ledger import PLAN_AMOUNTS, Config, Ledger, ledger_path, parse_date
from .notify import send_desktop, send_webhook
from .schedule import render_schedule


def _parser():
    data_dir = argparse.ArgumentParser(add_help=False)
    data_dir.add_argument("--data-dir", default=argparse.SUPPRESS, help="Override the ledger directory.")
    parser = argparse.ArgumentParser(
        prog="aistudio-credit-keeper", description="Track monthly Google AI Studio credits.", parents=[data_dir]
    )
    parser.add_argument("--version", action="version", version=__version__)
    subcommands = parser.add_subparsers(dest="command", required=True)
    init = subcommands.add_parser("init", parents=[data_dir], help="Initialize or update the plan.")
    init.add_argument("--plan", choices=PLAN_AMOUNTS, default="pro")
    init.add_argument("--amount", help="Override the monthly USD amount (required for custom).")
    init.add_argument("--renewal-day", type=int, default=1)
    init.add_argument("--expiring-days", type=int, default=30)

    status = subcommands.add_parser("status", parents=[data_dir], help="Show claim and expiry status.")
    status.add_argument("--json", action="store_true")
    status.add_argument("--month", metavar="YYYY-MM")
    status.add_argument("--today", metavar="YYYY-MM-DD")
    status.add_argument("--strict", action="store_true", help="Exit 2 if the selected month is unclaimed.")

    opener = subcommands.add_parser("open", parents=[data_dir], help="Open a Google credit page.")
    opener.add_argument("--target", choices=PAGES, default=DEFAULT_TARGET, help="Page to open (default: %(default)s).")
    opener.add_argument("--no-browser", action="store_true")

    record = subcommands.add_parser("record", parents=[data_dir], help="Record a confirmed credit grant.")
    record.add_argument("--date", metavar="YYYY-MM-DD", help="Issuance date (default: today).")
    record.add_argument("--month", metavar="YYYY-MM", help="Grant month (default: issuance month).")
    record.add_argument("--amount", help="Override the USD amount recorded for this grant.")
    record.add_argument("--note", default="")

    ledger = subcommands.add_parser("ledger", parents=[data_dir], help="List recorded claims.")
    history = ledger.add_mutually_exclusive_group()
    history.add_argument("--all", dest="active", action="store_false", help="Include expired grants (default).")
    history.add_argument("--active", action="store_true", help="List unexpired grants only.")
    ledger.set_defaults(active=False)
    ledger.add_argument("--json", action="store_true")

    check = subcommands.add_parser("check", parents=[data_dir], help="Check status and optionally send reminders.")
    check.add_argument("--cdp-url", help="Optional Chrome remote debugging endpoint.")
    check.add_argument(
        "--target", choices=PAGES, default=DEFAULT_TARGET, help="Page to inspect or open (default: %(default)s)."
    )
    check.add_argument("--notify", action="store_true", help="Use desktop notifications.")
    check.add_argument("--webhook-url", help="Override AISTUDIO_WEBHOOK_URL for this invocation.")
    check.add_argument("--open-if-unclaimed", action="store_true")
    check.add_argument("--json", action="store_true")

    schedule = subcommands.add_parser("schedule", parents=[data_dir], help="Render a scheduler configuration.")
    schedule.add_argument("--format", choices=("launchd", "cron", "github-actions"), required=True)
    schedule.add_argument("--hour", type=int, default=9)
    schedule.add_argument("--minute", type=int, default=0)
    schedule.add_argument("--day", type=int, default=1)
    return parser


def _format_status(summary):
    state = "claimed" if summary["claimed"] else "unclaimed in the local ledger"
    lines = [
        f'{summary["month"]}: {state} · {summary["plan"]} · ${summary["monthly_amount"]} per month',
        f'Expected renewal: {summary["renewal_date"]}',
        f'Unexpired recorded grants: ${summary["active_total"]}',
    ]
    for row in summary["expiring_soon"]:
        lines.append(
            f'Expiring soon: {row["month"]} · ${row["amount"]} · {row["expires_on"]} '
            f'({row["days_left"]} days left)'
        )
    return "\n".join(lines)


def _format_ledger(rows):
    if not rows:
        return "No matching claims."
    return "\n".join(
        f'{row["month"]} | ${row["amount"]} | issued {row["issued_on"]} | expires {row["expires_on"]} '
        f'| {row["days_left"]:+} days | {row["status"]}' + (f' | {row["note"]}' if row["note"] else "")
        for row in rows
    )


def _print_result(value, as_json, formatter):
    print(json.dumps(value, ensure_ascii=False, indent=2) if as_json else formatter(value))


def _format_check(summary):
    lines = [_format_status(summary)]
    if summary["browser"] is not None:
        browser = summary["browser"]
        lines.append(f'Browser hint: {browser["status"]}.')
        if browser.get("hint"):
            lines.append(browser["hint"])
        if browser["balance_hint"]:
            lines.append(f'Browser balance hint: {browser["balance_hint"]}')
    if summary["opened"]:
        lines.append("After claiming, run aistudio-credit-keeper record.")
    for channel, result in summary["notifications"].items():
        lines.append(f'{channel.capitalize()} notification: {result}.')
    return "\n".join(lines)


def _remind(summary, args, errors):
    if summary["claimed"] and not summary["expiring_soon"]:
        return {}
    title = "Google AI Studio credit reminder"
    text = _format_status(summary)
    if not summary["claimed"]:
        text += f'\nCheck {PAGES[args.target]} and record the claim.'
    payload = {"text": text, "title": title, "status": "expiring-soon" if summary["claimed"] else "unclaimed"}
    webhook_url = args.webhook_url or os.environ.get("AISTUDIO_WEBHOOK_URL")
    channels = {}
    if args.notify:
        channels["desktop"] = (send_desktop, (title, text))
    if webhook_url:
        channels["webhook"] = (send_webhook, (webhook_url, payload))
    results = {}
    for name, (sender, arguments) in channels.items():
        try:
            sender(*arguments)
            results[name] = "sent"
        except RuntimeError as error:
            errors.append(str(error))
            results[name] = "failed"
    return results


def _check(ledger, args, today):
    summary = ledger.summary(today.isoformat()[:7], today)
    url = PAGES[args.target]
    browser = inspect_via_cdp(args.cdp_url, url) if args.cdp_url else None
    opened = False
    errors = []
    if args.open_if_unclaimed and not summary["claimed"] and (browser or {}).get("status") != "claimed":
        try:
            opened = open_claim_page(args.target)
        except (OSError, RuntimeError):
            pass
        if not opened:
            errors.append(f"Could not open a browser. Open {url} manually.")
    notifications = _remind(summary, args, errors)
    result = {**summary, "browser": browser, "opened": bool(opened), "notifications": notifications}
    _print_result(result, args.json, _format_check)
    for error in errors:
        print(error, file=sys.stderr)
    return int(bool(errors))


def _run(args):
    if args.command == "open":
        url = PAGES[args.target]
        print(url)
        if not args.no_browser:
            if not open_claim_page(args.target):
                raise ValueError("Could not open a browser. Open the URL manually.")
            print("After claiming, run aistudio-credit-keeper record.")
        return 0

    path = ledger_path(getattr(args, "data_dir", None))
    if args.command == "init":
        config = Config.for_plan(args.plan, args.amount, args.renewal_day, args.expiring_days)
        Ledger.initialize(path, config)
        print(f"Saved {config.plan} plan (${config.amount:.2f} per month).")
    elif args.command == "schedule":
        print(render_schedule(args.format, args.hour, args.minute, args.day,
                              data_dir=str(path.parent.absolute())), end="")
    elif args.command == "record":
        issued_on = parse_date(args.date) if args.date is not None else date.today()
        month = args.month if args.month is not None else issued_on.isoformat()[:7]
        claim = Ledger.record(path, month, issued_on, args.amount, args.note)
        print(f"Recorded ${claim.amount:.2f} for {claim.month}. Expires on {claim.expires_on.isoformat()}.")
    else:
        ledger = Ledger.load(path)
        today = date.today()
        if args.command == "status":
            today = parse_date(args.today) if args.today is not None else today
            month = args.month if args.month is not None else today.isoformat()[:7]
            summary = ledger.summary(month, today)
            _print_result(summary, args.json, _format_status)
            return 2 if args.strict and not summary["claimed"] else 0
        if args.command == "ledger":
            _print_result(ledger.rows(today, active_only=args.active), args.json, _format_ledger)
        if args.command == "check":
            return _check(ledger, args, today)
    return 0


def main(argv=None):
    args = _parser().parse_args(argv)
    try:
        return _run(args)
    except FileNotFoundError:
        message = "Ledger not found. Run aistudio-credit-keeper init first."
    except ValueError as error:
        message = str(error)
    except OSError:
        message = "The operation failed. Check the ledger directory and its permissions."
    print(message, file=sys.stderr)
    return 1
