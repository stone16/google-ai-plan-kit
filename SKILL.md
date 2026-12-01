---
name: google-ai-plan-kit
description: Audit or claim Google AI Pro and Ultra subscription benefits, including monthly Cloud credits, YouTube, Flow, and Antigravity. Use in Claude Code, Codex, Antigravity, Cursor, or any browser-capable agent when a user wants to verify entitlements or find the next claim step.
---

# Google AI Pro / Ultra Full Benefits Kit

## Safety red lines

- Never enter passwords, two-factor codes, or passkeys. Never type card numbers or personal addresses. Never confirm a real charge, paid Prepay deposit, or credit purchase.
- Stop before any login, billing, or payment gate. Leave the official tab ready and report the page, the exact next click, and what the user should verify. Resume after the user completes that step. Continue other checks when possible.
- Audit first. Act only on a specifically authorized, clearly free benefit activation. Leave subscription cancellation, family changes, and overage settings to the user. Keep credentials, account identifiers, and financial details out of reports.

## Seven benefit checks

Use the user's existing signed-in browser if available. Confirm the plan, country, and family role from Google One or ask for those details without requesting identifiers. Use the offer shown to that account as evidence. If browser access is unavailable, give the official link and manual steps, and mark the result **Action Needed by You**.

1. **Monthly Gen AI & Cloud credits ($10 Pro / $40 Ultra 5x / $100 Ultra 20x).** Guide the user through accepting the [AI Studio terms](https://aistudio.google.com/onboarding), joining and linking their plan in the [Developer Program](https://developers.google.com/program), and creating or linking [Cloud Billing](https://aistudio.google.com/billing). In [Builders Hub Benefits](https://me.developers.google.com/benefits), the user selects the intended billing account on **Monthly Gen AI & Cloud credits**, checks **Always use this billing account**, and clicks **Apply**. Stop before account selection or setup and hand off the click sequence. Verify the credited amount and issuance or expiry date after the grant posts. Each grant expires 12 months after issuance. [Developer Program benefits FAQ](https://developers.google.com/profile/help/benefits)
2. **YouTube Premium and Family sharing.** Verify the exact included tier and its activation in [Google One Benefits](https://one.google.com/benefits). Check family manager and household eligibility for Ultra's Premium Family. Pro may show Premium Lite individual where offered. Compare with [YouTube paid memberships](https://www.youtube.com/paid_memberships) for a separately renewing standalone plan and report any overlap for the user to resolve.
3. **Google Flow video and image credits.** Open Flow from [Google Labs](https://labs.google) and verify the monthly allowance, remaining balance, and refresh date. Check for 1,000 on Pro, 10,000 on Ultra 5x, or 25,000 on Ultra 20x. Compare the current per-generation costs and point out any half-price, lower-cost, or lower-priority options shown. Keep Flow credits separate from purchased AI credits. [Flow credit guide](https://support.google.com/flow/answer/16526234)
4. **Antigravity quota and overage.** Verify the base quota or reset shown in [Antigravity](https://antigravity.google/) and check the [Google AI credit balance](https://one.google.com/ai/credits). Read the overage setting. **Never** pauses extra use at the base limit. **Always** spends available AI credits when the base quota runs out. Report the trade-off and any enabled auto-reload without changing settings. [Google One Ultra guide](https://support.google.com/googleone/answer/16286513)
5. **Google One storage, family sharing, and offers.** Verify the actual Pro allowance or Ultra's 20 TB (5x) / 30 TB (20x), and review the family-sharing switch and plan manager in [Google One Settings](https://one.google.com/settings). Check [Google One Benefits](https://one.google.com/benefits) for active or time-limited offers and their deadlines.
6. **Power-user perks.** In [NotebookLM](https://notebooklm.google.com) and [Gemini](https://gemini.google.com), check the account's notebook limits (up to 600 sources per Gemini Notebook where eligible) and whether Deep Research is available. In [Colab](https://colab.research.google.com), verify included compute units and GPU runtime access. For the Ultra-exclusive member Discord, look for an official invitation in [Google One Benefits](https://one.google.com/benefits) or through the [Ultra benefits guide](https://support.google.com/googleone/answer/16286513).
7. **US-only and region-restricted perks.** Verify current availability for Chrome auto-browse, Project Genie, Playground, Dreambeans, Google Health Premium, and Google Home Premium. The Ultra guide also flags Gemini capabilities in Google Earth as US-only. Apply the **US-Only** label only to a confirmed US-only feature on a non-US account. Project Genie, Playground, Health, and Home can have other supported markets, plus tier, age, or device requirements. [Plan comparison](https://one.google.com/about/google-ai-plans/) · [Chrome auto-browse](https://support.google.com/chrome/answer/16821166) · [Health and Home activation](https://support.google.com/googleone/answer/14674938) · [Project Genie](https://support.google.com/labs/answer/16875695) · [Dreambeans](https://blog.google/innovation-and-ai/models-and-research/google-labs/dreambeans-expansion-september-2026/)

## Final report

Return a Markdown table covering all seven categories. Split perks into separate rows when their outcomes differ. Use **Claimed** for verified active access, **Action Needed by You** for a handoff or unverified result, **Not Eligible** for a confirmed eligibility failure, and **US-Only** as described above. Give an exact next action and official link when action is needed. Estimate savings only for verified value the user can realistically use or a bill they can replace. Label grant face value separately from cash savings and use **Unknown** when the estimate lacks evidence.

| Benefit | Status | Next Step | Est. Monthly Value Saved |
| --- | --- | --- | --- |

If the bundled CLI is installed and the user wants a local record, use `aistudio-credit-keeper record` after confirming the grant. Offer the `launchd`, `cron`, or GitHub Actions reminder options if requested. See the [benefits reference](docs/benefits-checklist.md) for plan comparisons and the [CLI guide](README.md#method-b-local-monthly-ledger--automated-reminders) for commands when those files are available.
