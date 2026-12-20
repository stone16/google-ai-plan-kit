## Where things live

| Task | Location |
| --- | --- |
| Agent skill and claim workflow | [SKILL.md](SKILL.md) |
| Standalone prompts | [prompts/](prompts/) |
| Benefit tiers, sources, and verification points | [docs/benefits-checklist.md](docs/benefits-checklist.md) |
| CLI commands and output | `src/aistudio_credit_keeper/cli.py` |
| Claim dates, totals, and JSON persistence | `src/aistudio_credit_keeper/ledger.py` |
| Page classification and optional CDP | `src/aistudio_credit_keeper/browser.py` |
| Notifications and scheduler rendering | `src/aistudio_credit_keeper/notify.py`, `src/aistudio_credit_keeper/schedule.py` |
| Standalone workflow and its default schedule | `templates/github-actions-reminder.yml` |
| Project verification skill and feature map | [.agents/skills/verify/SKILL.md](.agents/skills/verify/SKILL.md) |
| Tests and user docs | `tests/`, `README.md`, `README.zh-CN.md` |

- Run `PYTHONPATH=src python3 -m unittest discover -s tests -v`. Exercise browser and network paths with mocks.
- Keep the core compatible with Python 3.9 and the standard library. Load optional Playwright only for CDP inspection.
- Keep browser inspection read-only and record claims through the explicit `record` command. Use anonymous fixtures and exclude secrets and real ledgers from version control.
- Update both READMEs when changing user-facing behavior. Regenerate the standalone workflow with `python -m aistudio_credit_keeper schedule --format github-actions` after changing its renderer.
