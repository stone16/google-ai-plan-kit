# Schedule rendering

Schedule rendering outputs ready-to-use reminder configurations for `github-actions`, `launchd`, and `cron` using the requested schedule timing and ledger data directory, and rejects out-of-range timing values.

## Sub-features

- `schedule-github-actions` renders the standalone GitHub Actions workflow matching `templates/github-actions-reminder.yml` on default timing.
- `schedule-launchd` renders valid macOS `launchd` XML plist output with the expected label, calendar interval, and `--data-dir`.
- `schedule-cron` renders a single-line crontab entry with shell-escaped paths and `check --notify`.
- `schedule-range-validation` rejects out-of-range `--hour`, `--minute`, or `--day` values.

## How to get to it (user POV)

- Run `python3 -m aistudio_credit_keeper [--data-dir <dir>] schedule --format <github-actions|launchd|cron> [--day <1-31>] [--hour <0-23>] [--minute <0-59>]`.

## Driving it with verify.sh

Preconditions:

- `/bin/bash .agents/skills/verify/scripts/verify.sh --doctor` prints `doctor: status=ok`.

- **Run schedule-rendering case.** Run `/bin/bash .agents/skills/verify/scripts/verify.sh --only schedule-rendering --evidence-dir "$EVIDENCE_DIR"`. Exit code `0` and `PASS [schedule-rendering]`.
- **Verify GitHub Actions template parity.** Diff `templates/github-actions-reminder.yml` against `PYTHONPATH=src python3 -m aistudio_credit_keeper schedule --format github-actions`. Exit code `0` with empty diff.
- **Verify launchd plist.** Run `schedule --format launchd --day 5 --hour 8 --minute 30` with `--data-dir <isolated_dir>` and parse stdout with `plistlib.loads`. Exit code `0`, `Label == "org.aistudio-credit-keeper.reminder"`, `StartCalendarInterval == {"Day": 5, "Hour": 8, "Minute": 30}`, and `ProgramArguments` contains the absolute `--data-dir`.
- **Verify cron output and error rejection.** Run `schedule --format cron --day 5 --hour 8 --minute 30` and confirm stdout starts with `30 8 5 * *` and contains `check --notify`. Run `schedule --format cron --hour 25` and confirm exit code `1` with range error on stderr.

## Gotchas

- `schedule` is pure rendering; it does not install `launchd` agents, edit user crontabs, or trigger GitHub Actions runs.
- Actually enabling a scheduled job in macOS `launchd`, `cron`, or GitHub Actions is a manual-only boundary.
