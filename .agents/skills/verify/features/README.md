# `google-ai-plan-kit` Verification Map

This directory is the maintained source for verifying the user-facing CLI behavior of `aistudio-credit-keeper` in `stone16/google-ai-plan-kit`. Read this index before driving the CLI, then follow the matching feature recipe.

## Baseline preconditions

- Run from the repository root with `PYTHONPATH="$PWD/src"` and `python3` (>= 3.9).
- Isolate every run with a disposable `HOME` and `--data-dir` under a fresh `mktemp -d` directory, with `AISTUDIO_WEBHOOK_URL` and `AISTUDIO_CREDIT_KEEPER_DIR` unset.
- Run `/bin/bash .agents/skills/verify/scripts/verify.sh --doctor` and require `doctor: status=ok`.
- Never touch `~/.config/aistudio-credit-keeper/`, real browser profiles, Chrome CDP sessions, Keychain, or live Google/webhook endpoints.

## Driving conventions

- Drive user-facing CLI subcommands via `PYTHONPATH=src python3 -m aistudio_credit_keeper ...` or `/bin/bash .agents/skills/verify/scripts/verify.sh --only <case_id>`.
- Treat quoted flags, fixed synthetic dates, and expected exit codes as literal.
- Confirm every write (`init`, `record`) with a second read-only view (`status --json`, `ledger --all --json`, or `ledger.json` readback).
- Tear down only scratch directories and loopback stub PIDs created by the run; retain proof artifacts in `--evidence-dir`.

## Proof and skip reporting

- CLI proof includes the command, stdout/stderr, exit code, and persisted file or stub request log when applicable.
- Report any skipped or manual-only path explicitly; zero executed cases exits `2` (`status=unverified`) and never counts as a pass.
- Do not report a manual-only browser, desktop notification, or external webhook path as verified through a local stub.

## Feature entry contract

Each feature file starts with an H1 title and one summary paragraph, followed by four H2 sections in order:
1. `Sub-features`
2. `How to get to it (user POV)`
3. `Driving it with verify.sh`
4. `Gotchas`

## Features

- [Ledger lifecycle](./ledger-lifecycle.md) covers `init`, `status`, `record`, `ledger`, plan updates, and validation/corruption error paths.
- [Check and reminders](./check-and-reminders.md) covers `check` with local loopback webhook delivery, secret URL redaction, quiet mode, and safe unreachable CDP fallback.
- [Page open](./page-open.md) covers `open --no-browser` URL resolution for all official Google targets and invalid target rejection.
- [Schedule rendering](./schedule-rendering.md) covers `schedule` output for `github-actions`, `launchd`, and `cron`, template parity, and invalid range rejection.
