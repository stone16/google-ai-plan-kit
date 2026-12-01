import plistlib
import shlex
import sys


_WORKFLOW = """name: AI Studio credit reminder

on:
  schedule:
    - cron: '__CRON__'
  workflow_dispatch:

permissions:
  issues: write

concurrency:
  group: aistudio-credit-reminder

jobs:
  remind:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/github-script@v8
        env:
          AISTUDIO_WEBHOOK_URL: ${{ secrets.AISTUDIO_WEBHOOK_URL }}
        with:
          script: |
            const month = new Date().toISOString().slice(0, 7);
            const title = `Google AI Studio credit reminder (${month})`;
            const text = "Check and claim this month's Developer Program credits in "
              + "https://me.developers.google.com/benefits then record the claim in your local ledger.";
            const url = process.env.AISTUDIO_WEBHOOK_URL;
            if (url) {
              try {
                const destination = new URL(url);
                if (destination.protocol !== 'https:' || destination.username || destination.password) throw new Error();
                let payload = { text, title, status: 'reminder' };
                const host = destination.hostname;
                const feishu = ['open.feishu.cn', 'open.larksuite.com'].includes(host);
                const dingtalk = host === 'oapi.dingtalk.com';
                if (['hooks.slack.com', 'hooks.slack-gov.com'].includes(host)) payload = { text };
                if (['discord.com', 'discordapp.com', 'canary.discord.com', 'ptb.discord.com'].includes(host)) {
                  payload = { content: text };
                }
                if (feishu) payload = { msg_type: 'text', content: { text } };
                if (dingtalk) payload = { msgtype: 'text', text: { content: text } };
                if (host === 'ntfy.sh' && destination.pathname.length > 1) {
                  const topic = decodeURIComponent(destination.pathname.replace(/^\\/+|\\/+$/g, ''));
                  payload = { topic, message: text, title };
                  destination.pathname = '/';
                }
                const response = await fetch(destination, {
                  method: 'POST', headers: { 'Content-Type': 'application/json' },
                  body: JSON.stringify(payload), redirect: 'error', signal: AbortSignal.timeout(10000),
                });
                if (!response.ok) throw new Error();
                if (feishu || dingtalk) {
                  const result = await response.json();
                  const code = dingtalk ? result.errcode : (result.code ?? result.StatusCode);
                  if (code !== 0) throw new Error();
                }
              } catch {
                core.setFailed('Webhook delivery failed. Check the configured endpoint and its permissions.');
              }
              return;
            }
            const repo = context.repo;
            const issues = await github.paginate(github.rest.issues.listForRepo, {
              ...repo, state: 'all', since: `${month}-01T00:00:00Z`, per_page: 100,
            });
            if (!issues.some(issue => !issue.pull_request && issue.title === title)) {
              await github.rest.issues.create({ ...repo, title, body: text });
            }
"""


def render_schedule(kind, hour=9, minute=0, day=1, executable=None, data_dir=None):
    if not 0 <= hour <= 23 or not 0 <= minute <= 59 or not 1 <= day <= 31:
        raise ValueError("Schedule requires hour 0–23, minute 0–59, and day 1–31.")
    timing = f"{minute} {hour} {day} * *"
    if kind == "github-actions":
        return _WORKFLOW.replace("__CRON__", timing)
    command = [executable or sys.executable, "-m", "aistudio_credit_keeper"]
    if data_dir is not None:
        command.extend(["--data-dir", data_dir])
    command.extend(["check", "--notify"])
    if kind == "launchd":
        return plistlib.dumps({
            "Label": "org.aistudio-credit-keeper.reminder",
            "ProgramArguments": command,
            "StartCalendarInterval": {"Day": day, "Hour": hour, "Minute": minute},
        }).decode("utf-8")
    if kind == "cron":
        if any("\n" in argument or "\r" in argument or "\\" in argument for argument in command):
            raise ValueError("Cron command paths cannot contain line breaks or backslashes.")
        return timing + " " + shlex.join(command).replace("%", r"\%") + "\n"
    raise ValueError("Unknown schedule format.")
