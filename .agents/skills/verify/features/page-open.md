# Page open

Page open resolves official Google AI Studio and Developer Program URLs by target name and prints the exact destination URL, optionally without launching a browser.

## Sub-features

- `open-official-targets` prints exact official HTTPS URLs for `benefits`, `billing`, `home`, and `program` with `--no-browser`.
- `open-invalid-target` rejects unknown target names with a non-zero exit code.

## How to get to it (user POV)

- Run `python3 -m aistudio_credit_keeper open --target <benefits|billing|home|program> --no-browser`.

## Driving it with verify.sh

Preconditions:

- `/bin/bash .agents/skills/verify/scripts/verify.sh --doctor` prints `doctor: status=ok`.

- **Run page-open case.** Run `/bin/bash .agents/skills/verify/scripts/verify.sh --only page-open --evidence-dir "$EVIDENCE_DIR"`. Exit code `0` and `PASS [page-open]`.
- **Verify all four official URLs.** Run `PYTHONPATH=src python3 -m aistudio_credit_keeper open --target <target> --no-browser` for `benefits`, `billing`, `home`, and `program`. Each exits `0` and prints `https://me.developers.google.com/benefits`, `https://aistudio.google.com/billing`, `https://aistudio.google.com/`, and `https://developers.google.com/program` respectively.
- **Reject invalid target.** Run `PYTHONPATH=src python3 -m aistudio_credit_keeper open --target nonexistent-target --no-browser`. Exits non-zero (`2`) with argparse choice error on stderr.

## Gotchas

- Always pass `--no-browser` in automated verification so `webbrowser.open` is never invoked.
- Actually launching a browser and signing in to Google pages is a manual-only boundary.
