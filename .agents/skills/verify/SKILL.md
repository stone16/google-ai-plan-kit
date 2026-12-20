---
name: verify
description: Verify the `aistudio-credit-keeper` CLI in `stone16/google-ai-plan-kit` end to end using isolated temp ledgers, synthetic fixtures, and a local loopback webhook stub. Use before opening or approving a PR, after changing CLI/ledger/browser/notify/schedule code, or when proving behavior without touching real user state or live Google accounts.
---

# Verify `google-ai-plan-kit` (`aistudio-credit-keeper`)

This skill drives the real Python CLI (`python3 -m aistudio_credit_keeper`) in isolated temporary directories with synthetic plan/credit data and a local loopback webhook stub, alongside the existing `unittest` suite.

## Safety Boundary

- Never read or write `~/.config/aistudio-credit-keeper/ledger.json`, real browser profiles, Chrome CDP sessions, macOS Keychain, or personal secrets.
- Never call live Google URLs, Google authentication, billing/credit APIs, real external webhooks (Slack/Discord/Feishu/DingTalk/ntfy.sh), or OS desktop notification UI (`--notify`).
- Always unset `AISTUDIO_WEBHOOK_URL`, `AISTUDIO_CREDIT_KEEPER_DIR`, and proxy variables (`http_proxy`, `https_proxy`, `all_proxy`, `HTTP_PROXY`, `HTTPS_PROXY`, `ALL_PROXY`), set `NO_PROXY=127.0.0.1,localhost` and `PYTHONDONTWRITEBYTECODE=1`, set `HOME` to a disposable temp directory, and pass `--data-dir` to an isolated temp path.

## Launch

`aistudio-credit-keeper` is a short-lived Python 3.9+ stdlib CLI (no long-running server).

1. Run from the repository root with `PYTHONPATH="$PWD/src"` and `python3` (>= 3.9).
2. Create an isolated scratch directory and an explicit evidence directory outside that scratch directory:
   ```sh
   EVIDENCE_DIR="$(mktemp -d "${TMPDIR:-/tmp}/google-ai-plan-kit-verify-evidence.XXXXXX")"
   ```
3. For webhook verification, `.agents/skills/verify/scripts/verify.sh` starts `.agents/skills/verify/scripts/webhook_stub.py` on `127.0.0.1:0` (ephemeral loopback port), waits for its atomic ready-file JSON, and kills only that PID on exit.

## Doctor

Run the read-only preflight check first whenever anything looks off:

```sh
/bin/bash .agents/skills/verify/scripts/verify.sh --doctor
```

Doctor checks `/bin/bash` version, `python3` >= 3.9, `src/aistudio_credit_keeper` and `tests/` presence, `PYTHONPATH=src python3 -m aistudio_credit_keeper --version`, and current git `HEAD` SHA. It writes nothing and exits `0` on `doctor: status=ok` or `1` on failure.

## Drive

Run the full verification suite (compatible with macOS default `/bin/bash` 3.2):

```sh
/bin/bash .agents/skills/verify/scripts/verify.sh --evidence-dir "$EVIDENCE_DIR"
```

Run a single mapped feature or subset:

```sh
/bin/bash .agents/skills/verify/scripts/verify.sh --only ledger-lifecycle --evidence-dir "$EVIDENCE_DIR"
```

Available case IDs:
- `unit-baseline`: runs the full unmodified `tests/` suite (`PYTHONPATH=src python3 -m unittest discover -s tests -v`).
- `ledger-lifecycle`: exercises `init`, `status --strict --json`, `record`, `ledger --all --json`, plan updates preserving claims, and error paths (record before init, duplicate month, invalid amount/date, malformed ledger preservation).
- `check-and-reminders`: starts `webhook_stub.py` on `127.0.0.1:0`, verifies unclaimed webhook POST, HTTP 500 failure exit code + secret URL redaction, quiet mode when claimed, and safe `--cdp-url http://127.0.0.1:1` fallback hint.
- `page-open`: verifies `open --target <benefits|billing|home|program> --no-browser` exact URLs and invalid target rejection.
- `schedule-rendering`: verifies `schedule --format github-actions` parity with `templates/github-actions-reminder.yml`, valid `launchd` plist XML, `cron` formatting, and out-of-range hour rejection.

Exit codes (never silently green):
- `0`: `status=verified` (`executed > 0` and `failed == 0`).
- `1`: `status=failed` (`failed > 0`, doctor failed, or unknown `--only` case ID).
- `2`: `status=unverified` (`executed == 0`, e.g., `--skip-all`).
- `130` / `143`: interrupted by `SIGINT` / `SIGTERM` after cleaning up scratch and loopback stub PID (never writes `status=verified`).

## Evidence

Proof artifacts are written to `$EVIDENCE_DIR` (surviving scratch cleanup):
- `summary.txt`: bash version, Python version, repo root, evidence path, `executed/passed/failed/skipped` counts, and `status`.
- `cases.log`: doctor output and per-case `PASS`/`FAIL`/`SKIP` lines.
- `unit-baseline.txt`: full `unittest -v` transcript.
- `ledger-snapshot.json`: persisted `ledger.json` readback after mutations.
- `webhook-requests.jsonl`: NDJSON of loopback HTTP POST payloads received by `webhook_stub.py`.

Proof standards:
- Exercise real CLI entry points, not internal helpers.
- Pair positive assertions (non-empty JSON/text output, persisted `ledger.json`, received webhook payload) with negative assertions (exit codes, stderr messages, secret URL redaction, unmodified corrupt ledger).
- Never claim manual-only paths as automated passes.

### Manual-Only Boundaries (Out of Automated Scope)

The following require human action in a real environment and remain unverified by this skill:
- Live Google sign-in, `me.developers.google.com/benefits`, `aistudio.google.com/billing`, and real credit claiming.
- Live Chrome remote debugging (`--cdp-url` against a signed-in browser) and optional Playwright install (`pip install -e ".[browser]"`).
- OS desktop notifications (`check --notify` via `osascript` / `notify-send`).
- Real external webhook providers (Slack, Discord, Feishu, DingTalk, `ntfy.sh`) and GitHub Actions scheduled workflow execution.

## Cleanup

`verify.sh` traps `EXIT` for cleanup and traps `INT` (`exit 130`) and `TERM` (`exit 143`) so interrupted runs clean up and exit non-zero without writing `status=verified`:
1. Terminate only `$STUB_PID` (the loopback `webhook_stub.py` process started by this run), never killing by process name.
2. Remove only `$RUN_SCRATCH` (the run's `mktemp -d` directory).
3. Leave `$EVIDENCE_DIR` intact so proof artifacts survive teardown (reused evidence directories clear only the five harness-managed filenames at run start).

## Helpers

- [scripts/verify.sh](scripts/verify.sh): executable `/bin/bash` 3.2 harness. Run `/bin/bash .agents/skills/verify/scripts/verify.sh --help` for flags (`--doctor`, `--only`, `--skip-all`, `--evidence-dir`, `--repo-root`, `--python`).
- [scripts/webhook_stub.py](scripts/webhook_stub.py): executable Python 3.9+ stdlib loopback HTTP server (`127.0.0.1:0`), started and torn down automatically by `verify.sh`.

## Feature Map

See [features/README.md](features/README.md) for the maintained user-facing feature index and per-feature driving recipes. Use `/maintain-verification-skill` to keep the map aligned when CLI commands or behaviors change.
