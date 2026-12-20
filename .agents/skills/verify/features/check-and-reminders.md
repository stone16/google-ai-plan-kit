# Check and reminders

Check evaluates the current month's local ledger status, optionally delivers a reminder to a configured webhook when credits are unclaimed or expiring soon, stays quiet when already claimed with nothing expiring soon, and optionally reports read-only browser CDP hints.

## Sub-features

- `check-webhook-unclaimed` POSTs a JSON reminder payload when the current month is unclaimed.
- `check-webhook-redaction` exits `1` on webhook failure and redacts the webhook URL from stderr and stdout.
- `check-claimed-quiet` sends no webhook notification once the current month is recorded and no grants are expiring soon.
- `check-cdp-fallback` returns a safe `browser.status == "unknown"` with a non-empty `hint` when Playwright is absent or the loopback CDP endpoint is unreachable.

## How to get to it (user POV)

- Run `python3 -m aistudio_credit_keeper --data-dir <dir> check [--webhook-url <url>] [--cdp-url <url>] [--target <page>] [--json]`.

## Driving it with verify.sh

Preconditions:

- `/bin/bash .agents/skills/verify/scripts/verify.sh --doctor` prints `doctor: status=ok`.
- `AISTUDIO_WEBHOOK_URL` is unset so no real external webhook is ever called.
- `scripts/webhook_stub.py` is started on `127.0.0.1:0` only for the duration of this case and terminated by PID in cleanup.

- **Run check-and-reminders case.** Run `/bin/bash .agents/skills/verify/scripts/verify.sh --only check-and-reminders --evidence-dir "$EVIDENCE_DIR"`. Exit code `0`, `PASS [check-and-reminders]`, and `$EVIDENCE_DIR/webhook-requests.jsonl` records the loopback POST payloads.
- **Unclaimed webhook delivery.** On a freshly initialized isolated ledger, run `check --webhook-url "$STUB_URL" --json`. Exit code `0`, `"claimed": false`, `"notifications": {"webhook": "sent"}`, and `webhook-requests.jsonl` records one POST to `/webhook` with `"status": "unclaimed"` and `https://me.developers.google.com/benefits`.
- **Failing webhook redaction.** Run `check --webhook-url "$STUB_FAIL_URL" --json` where the URL contains `synthetic-secret-do-not-echo`. Exit code `1`, stderr prints `Webhook delivery failed. Check the configured endpoint and its permissions.`, and neither stdout nor stderr contains `synthetic-secret-do-not-echo`.
- **Quiet after claim.** Record the current month (`record --note "synthetic-current-month"`), then re-run `check --webhook-url "$STUB_URL" --json`. Exit code `0`, `"claimed": true`, `"notifications": {}`, and no additional POST is received by the stub.
- **Safe CDP fallback.** Run `check --cdp-url "http://127.0.0.1:1" --json`. Exit code `0`, `"browser.status": "unknown"`, and non-empty `"browser.hint"`.

## Gotchas

- `check` always evaluates against `date.today()` (it has no `--today` flag), so claiming the current month requires `record` without a backdated `--month`.
- Never pass `--notify` or `--open-if-unclaimed` in automated runs: `--notify` invokes `osascript`/`notify-send`, and `--open-if-unclaimed` launches the system browser.
- Never point `--cdp-url` at a real Chrome debugging port (e.g., `9222`). Live CDP inspection, OS notifications, and external webhook providers remain manual-only boundaries.
