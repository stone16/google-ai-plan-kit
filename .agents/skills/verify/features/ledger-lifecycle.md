# Ledger lifecycle

Ledger lifecycle lets a user initialize a credit plan, check monthly claim and expiry status, record confirmed grants, inspect grant history, update plan settings without losing prior claims, and receive clear errors on invalid or malformed state.

## Sub-features

- `ledger-init` creates a new `ledger.json` for a preset or custom plan.
- `ledger-status-strict` reports monthly claim status as text or JSON and exits `2` when `--strict` sees an unclaimed month.
- `ledger-record` appends a confirmed monthly credit grant with automatic 1-year calendar expiration.
- `ledger-list` lists recorded grants (`--all` or `--active`, text or `--json`).
- `ledger-errors` rejects recording before init, duplicate months, invalid amounts/dates, and preserves malformed `ledger.json` untouched.

## How to get to it (user POV)

- Run `python3 -m aistudio_credit_keeper --data-dir <dir> init --plan <plan> [--amount <usd>] [--renewal-day <1-31>] [--expiring-days <n>]`.
- Run `python3 -m aistudio_credit_keeper --data-dir <dir> status [--month YYYY-MM] [--today YYYY-MM-DD] [--strict] [--json]`.
- Run `python3 -m aistudio_credit_keeper --data-dir <dir> record [--date YYYY-MM-DD] [--month YYYY-MM] [--amount <usd>] [--note <text>]`.
- Run `python3 -m aistudio_credit_keeper --data-dir <dir> ledger [--all|--active] [--json]`.

## Driving it with verify.sh

Preconditions:

- `/bin/bash .agents/skills/verify/scripts/verify.sh --doctor` prints `doctor: status=ok`.
- An isolated temp `--data-dir` and `HOME` are used; no real ledger directory is touched.

- **Run full lifecycle case.** Run `/bin/bash .agents/skills/verify/scripts/verify.sh --only ledger-lifecycle --evidence-dir "$EVIDENCE_DIR"`. Exit code `0`, `PASS [ledger-lifecycle]`, and `$EVIDENCE_DIR/ledger-snapshot.json` contains the persisted plan and `2026-03` grant.
- **Reject record before init.** Run `PYTHONPATH=src python3 -m aistudio_credit_keeper --data-dir "$TMP_DIR/new" record --date 2026-03-15`. Exit code `1`, stderr prints `Ledger not found. Run aistudio-credit-keeper init first.`, and `$TMP_DIR/new` is not created.
- **Initialize plan and check strict unclaimed.** Run `init --plan ultra-5x --renewal-day 15 --expiring-days 30`, then `status --month 2026-03 --today 2026-03-15 --strict --json`. `init` exits `0` with `Saved ultra-5x plan ($40.00 per month).`; `status --strict` exits `2` with `"claimed": false` and `"active_total": "0.00"`.
- **Record grant and confirm readback.** Run `record --date 2026-03-15 --month 2026-03 --note "synthetic-mar-grant"`, then re-run `status --month 2026-03 --today 2026-03-15 --strict --json`. `record` exits `0` with `Expires on 2027-03-15.`; `status --strict` exits `0` with `"claimed": true` and `"active_total": "40.00"`.
- **Verify error paths and plan update preservation.** Re-recording `2026-03` exits `1` (`already recorded`); `init --plan custom --amount -5` exits `1`; `record --date 2026-02-30` exits `1`; re-running `init --plan pro --renewal-day 1` preserves the `2026-03` `$40.00` claim in `ledger --all --json`; a corrupt `ledger.json` causes `status` to exit `1` (`Invalid ledger data`) without modifying the file.

## Gotchas

- `ledger --active` evaluates against `date.today()` (it has no `--today` flag), whereas `status` accepts `--today YYYY-MM-DD`. Use `ledger --all --json` when checking fixed historical synthetic dates.
- Always pass `--data-dir` (or unset `AISTUDIO_CREDIT_KEEPER_DIR` and override `HOME`) so commands never fall back to `~/.config/aistudio-credit-keeper/ledger.json`.
- `status --strict` intentionally exits `2` when unclaimed; treat exit `2` as the expected unclaimed signal, not a crash.
