[English](README.md) · [简体中文](README.zh-CN.md)

# Google AI Pro / Ultra Full Benefits Kit

`google-ai-plan-kit` helps you see what your Google AI plan includes, claim eligible benefits, and track when your monthly Cloud credits expire. It bundles a copy-paste prompt, an installable agent skill, and the zero-dependency `aistudio-credit-keeper` CLI.

| Choose a method | What you get |
| --- | --- |
| [Method A · Hand to your AI agent (recommended)](#method-a-hand-to-your-ai-agent-recommended) | Audit all seven benefit categories in your browser and get the exact next step for each. |
| [Method B · Local monthly ledger and reminders](#method-b-local-monthly-ledger--automated-reminders) | Open Builders Hub Benefits, record grants, track 12-month expiry, and schedule reminders. |

## Method A: Hand to your AI agent (recommended)

Copy the [English prompt](prompts/audit-and-claim.md) or [简体中文 prompt](prompts/audit-and-claim.zh-CN.md) into Claude Code, Codex, Antigravity, Cursor, or any browser-capable AI agent. It works without installing the kit. The agent can use a browser session you already signed in to and hands you the exact next click at login, billing, or payment screens.

For repeat use, copy [SKILL.md](SKILL.md) into a `google-ai-plan-kit` folder under your tool's workspace skills directory. Use `.claude/skills/` for Claude Code, `.agents/skills/` for Codex or Antigravity, and `.cursor/skills/` for Cursor. Start a new session and ask for a Google AI benefits audit. [Claude Code](https://code.claude.com/docs/en/skills) · [Codex](https://developers.openai.com/codex/skills) · [Antigravity](https://antigravity.google/docs/skills) · [Cursor](https://cursor.com/docs/skills)

### What the audit covers

| Benefit | Google AI Pro | Ultra 5x | Ultra 20x |
| --- | --- | --- | --- |
| Monthly Gen AI & Cloud credits | $10 | $40 | $100 |
| YouTube Premium | Lite individual where offered | Premium Family where offered | Premium Family where offered |
| Google Flow monthly video and image credits | 1,000 | 10,000 | 25,000 |
| Antigravity and Gemini usage | Antigravity Pro quota, check each overage setting | 5x Antigravity quota, check each overage setting | 20x Antigravity quota, check each overage setting |
| Google One storage, family sharing, and offers | 5 TB on the current plan comparison, verify account | 20 TB | 30 TB |
| Gemini Notebook, Deep Research, Colab, Discord | Expanded access and included Colab compute | Higher caps and Ultra member Discord | Highest Ultra access and Ultra member Discord |
| US-only and region-restricted perks | Check Chrome auto-browse, Playground, Dreambeans, Health, and Home | Also check Project Genie eligibility | Also check Project Genie eligibility |

> **US-only and regional perks.** Skip confirmed US-only offers if your account is outside the US, such as Ultra's Gemini features in Google Earth. Chrome auto-browse and Dreambeans have US rollouts. Playground also lists India, Project Genie has expanded to other countries, and Google Health Premium and Home Premium have their own country and device requirements. [Benefits reference and official links](docs/benefits-checklist.md)

- Check your AI credit balance, expiration, and usage history in [Google One AI activity](https://one.google.com/ai/activity). The [AI credits purchase page](https://one.google.com/ai/credits) is for top-up packages only.
- Check Gemini limits and whether **Extra usage** (overage billing) is **Off** or **On** in [Gemini Usage](https://gemini.google.com/usage).
- Use [Google Flow](https://flow.google.com/). The older `labs.google/fx/tools/flow` address may fail to connect.
- Open [Gemini Notebook](https://notebook.google.com/), formerly NotebookLM. `notebooklm.google.com` redirects there. A blank notebook may show the `ULTRA` badge without displaying the 600-source cap for eligible notebooks.
- The Ultra-exclusive Discord invite typically arrives in your Ultra welcome email and may be absent from Google One Benefits. Flow links to the separate public [Google Labs Discord](https://discord.com/invite/googlelabs).
- If Google Play Points Gold appears in [Google One Benefits](https://one.google.com/benefits) for your US Google Payments account, redeem it in the mobile Google Play Store app only.

## Method B: Local monthly ledger & automated reminders

The `aistudio-credit-keeper` CLI tracks monthly Cloud grants and their 12-month expiry. Its default target is Google Builders Hub Benefits. Use the optional read-only Chrome DevTools Protocol (CDP) check for page hints, and set reminders through launchd, cron, or GitHub Actions.

From the repository directory, install with Python 3.9 or newer. The core has no third-party runtime dependencies.

```sh
python3 -m venv .venv
. .venv/bin/activate
python -m pip install .
```

```sh
aistudio-credit-keeper init --plan pro
aistudio-credit-keeper open
aistudio-credit-keeper record
```

`open` defaults to Google Builders Hub Benefits at `https://me.developers.google.com/benefits`. Use `--target billing` for AI Studio billing, `--target home` for the AI Studio home page, or `--target program` for Google Developer Program. Add `--no-browser` to print the URL. Confirm the grant before running `record`. For a past grant, use the issuance date shown by Google and specify `--month` if the grant month differs.

```sh
aistudio-credit-keeper record --month 2024-02 --date 2024-02-29 --amount 10 --note "February grant"
aistudio-credit-keeper status --month 2024-02 --today 2025-02-01 --json
aistudio-credit-keeper ledger --active
```

`init` also accepts `--plan ultra-5x`, `--plan ultra-20x`, or `--plan custom --amount 15`. Rerunning it updates plan settings and preserves prior claims. A grant month can be recorded once. Set the expected claim day with `--renewal-day` and the expiry warning window with `--expiring-days` (default 30). In short months the expected renewal date moves to the last day of the month.

`status --strict` exits 2 when the selected month has no recorded claim as of the selected date. Ordinary status reports exit 0, even when there are warnings. The anniversary date is treated as expired. February 29 expires on February 28 the following year. The unexpired total is the sum of the face values of recorded grants within their validity windows. See AI Studio for actual unused credit and billing balances.

The ledger lives at `~/.config/aistudio-credit-keeper/ledger.json`. Set `AISTUDIO_CREDIT_KEEPER_DIR` or pass `--data-dir` to use another directory. The flag takes precedence. Back up the JSON file to preserve claim history.

## First-Time Setup Checklist

Use the Google account with the eligible Pro or Ultra subscription for all four steps.

1. Accept the AI Studio Terms of Service. [AI Studio onboarding](https://aistudio.google.com/onboarding)
2. Join Google Developer Program and link your Google AI Pro or Ultra plan. [Google Developer Program](https://developers.google.com/program)
3. Create or link a Google Cloud Billing account. [AI Studio billing](https://aistudio.google.com/billing)
4. Open Benefits in Google Builders Hub. On the **Monthly Gen AI & Cloud credits** card, select your billing account, check **Always use this billing account**, and click **Apply**. Each grant expires 12 months after issuance. [Google Builders Hub Benefits](https://me.developers.google.com/benefits)

## Optional Chrome inspection

`open` is the guided claim flow. For a read-only hint from the page, install the optional browser extra and connect to an already running Chrome DevTools endpoint after signing in to AI Studio in that Chrome profile.

```sh
python -m pip install -e ".[browser]"
aistudio-credit-keeper check --cdp-url http://127.0.0.1:9222 --json
```

Enable remote debugging on loopback with Chrome’s `--remote-debugging-port=9222` and use a separate, non-default `--user-data-dir` when Chrome requires one. Sign in manually in that profile. Keep the debug port private since clients with access can control the session.

The inspection reports recognized claim or sign-in phrases and may show a labeled balance or monthly grant amount. It reports `setup_required` when Builders Hub has no billing account available, when AI Studio redirects to onboarding or requires prepay billing, or when the Developer Program prompts you to link your plan. Changes to page copy, language, or layout can produce `unknown`.

With `--cdp-url`, `check` inspects Google Builders Hub Benefits by default. It accepts the same `--target billing`, `--target home`, and `--target program` alternatives as `open`. With `--open-if-unclaimed`, it opens the selected page when the ledger has no claim and the inspection found none.

## Reminders

Unclaimed-credit reminders link to the page selected by `check --target`, which defaults to Builders Hub Benefits. The standalone GitHub Actions workflow always links to Builders Hub Benefits.

`check --notify` uses macOS Notification Center or Linux `notify-send`. Use `AISTUDIO_WEBHOOK_URL` for webhook delivery, or `check --webhook-url` for a one-off override. Configured channels send when the current month is unclaimed or a grant is expiring soon. The desktop flag and webhook URL can be combined. A failed delivery returns exit code 1.

Custom endpoints receive a JSON POST with `text`, `title`, and `status`. Standard Slack, Discord, Feishu/Lark, DingTalk, and public ntfy webhook URLs receive provider-specific JSON. Configure provider security settings that accept these requests or use an adapter for request signing or keyword requirements. For Bark or self-hosted ntfy, use an adapter that accepts the generic JSON payload and forwards it in the receiver’s required format. Use HTTPS when sending to a remote receiver.

### macOS launchd

```sh
mkdir -p "$HOME/Library/LaunchAgents"
aistudio-credit-keeper schedule --format launchd --day 1 --hour 9 --minute 0 \
  > "$HOME/Library/LaunchAgents/org.aistudio-credit-keeper.reminder.plist"
launchctl bootstrap "gui/$(id -u)" "$HOME/Library/LaunchAgents/org.aistudio-credit-keeper.reminder.plist"
```

### Cron

Generate a line and paste it into `crontab -e`.

```sh
aistudio-credit-keeper schedule --format cron --day 1 --hour 9 --minute 0
```

Both local schedules use the selected Python installation and ledger directory. Provide any webhook setting through the scheduler’s environment. Desktop delivery on Linux requires access to the logged-in desktop’s notification service. Choose a day from 1–28 to get a reminder every month.

### GitHub Actions

Copy the [standalone workflow](templates/github-actions-reminder.yml) into `.github/workflows/` on your repository’s default branch. It runs at 09:00 UTC on the first day of each month and can be run manually. Use a private repository if you want the reminder issue to be private. Add the repository secret `AISTUDIO_WEBHOOK_URL` for HTTPS webhook delivery. Without that secret, the workflow creates a GitHub Issue once per UTC month. It runs independently of the local ledger.

To generate a different UTC schedule, run the following command from your reminder repository.

```sh
mkdir -p .github/workflows
aistudio-credit-keeper schedule --format github-actions --day 1 --hour 1 --minute 15 \
  > .github/workflows/aistudio-credit-reminder.yml
```

## FAQ

**Can family members claim separate Cloud credits?** The eligible primary subscriber can claim the grant. Shared members can use eligible family benefits, including YouTube Premium Family on qualifying Ultra accounts. [Developer Program benefits FAQ](https://developers.google.com/profile/help/benefits)

**Will an old YouTube Premium plan stop renewing?** Check the bundled offer and your paid membership before changing either. Google applies different activation rules to existing memberships. [Google One Benefits](https://one.google.com/benefits) · [YouTube paid memberships](https://www.youtube.com/paid_memberships)

**Why does Prepay need a positive paid balance?** AI Studio applies promotional credits before paid balance as long as the Prepay paid balance stays above $0. Check both values in AI Studio.

**Why does the CLI ask me to claim manually?** Google authentication can require two-factor authentication or a passkey. You stay in control of the signed-in browser and confirm the grant directly in Builders Hub.

## Security and privacy

The ledger stores plan settings, grant month, issuance date, amount, and optional notes. Keep sensitive information out of notes. The CLI stores or exports no Google credentials, cookies, or API keys. The browser hint stays local, and notifications contain reminder text built from local grant dates and amounts. The GitHub workflow sends a fixed reminder and needs no Google credentials.

The prompt and skill leave sign-in, billing account setup, and payments to you. Use official Google pages for those steps and keep credentials and account details out of the agent report.

MIT license.
