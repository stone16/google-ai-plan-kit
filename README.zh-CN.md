[English](README.md) · [简体中文](README.zh-CN.md)

# Google AI Pro / Ultra 全权益工具包

`google-ai-plan-kit` 帮你查清 Google AI 套餐都包含什么、哪些权益还没领，以及已领的每月 Cloud 额度什么时候到期。工具包包含一份可直接复制的提示词、可安装的 Agent Skill，以及零运行时依赖的 `aistudio-credit-keeper` CLI。

| 用法 | 适合做什么 |
| --- | --- |
| [方式 A · 交给 AI Agent（推荐）](#方式-a交给-ai-agent推荐) | 在浏览器里查完七类权益，逐项告诉你下一步点哪里。 |
| [方式 B · 用本地账本和自动提醒](#方式-b用本地账本和自动提醒) | 打开 Builders Hub 权益页、登记额度、跟踪 12 个月到期日，按月提醒。 |

## 方式 A：交给 AI Agent（推荐）

复制[简体中文提示词](prompts/audit-and-claim.zh-CN.md)或[英文提示词](prompts/audit-and-claim.md)，粘贴到 Claude Code、Codex、Antigravity、Cursor，或任意能操作浏览器的 AI Agent，无需安装工具包。Agent 可以用你已经登录的浏览器会话。遇到登录、账单或付款页面时，它会停下来，告诉你下一步具体点哪里。

经常用的话，把 [SKILL.md](SKILL.md) 复制到工作区的技能目录下，文件夹命名为 `google-ai-plan-kit`。Claude Code 用 `.claude/skills/`，Codex 和 Antigravity 用 `.agents/skills/`，Cursor 用 `.cursor/skills/`。新开会话后，让 Agent 核查 Google AI 套餐权益。[Claude Code](https://code.claude.com/docs/en/skills) · [Codex](https://developers.openai.com/codex/skills) · [Antigravity](https://antigravity.google/docs/skills) · [Cursor](https://cursor.com/docs/skills)

### 七类权益一览

| 权益 | Google AI Pro | Ultra 5x | Ultra 20x |
| --- | --- | --- | --- |
| 每月 Gen AI & Cloud 额度 | $10 | $40 | $100 |
| YouTube Premium | 支持地区提供 Lite 个人版 | 支持地区提供 Premium 家庭版 | 支持地区提供 Premium 家庭版 |
| Google Flow 每月视频和图片额度 | 1,000 | 10,000 | 25,000 |
| Antigravity 和 Gemini 用量 | Antigravity Pro 配额，分别检查超额设置 | Antigravity 5x 配额，分别检查超额设置 | Antigravity 20x 配额，分别检查超额设置 |
| Google One 存储、家庭共享和活动 | 官网当前列 5 TB，以账号为准 | 20 TB | 30 TB |
| Gemini Notebook、Deep Research、Colab、Discord | 更高用量，含 Colab 算力 | 更高上限，含 Ultra 会员 Discord | Ultra 最高档用量，含会员 Discord |
| 仅限美国或有地区限制的权益 | 查 Chrome auto-browse、Playground、Dreambeans、Health 和 Home | 另查 Project Genie 资格 | 另查 Project Genie 资格 |

> **仅限美国和地区限制。** 非美国账号可以跳过已确认仅限美国的项目，例如 Ultra 的 Google Earth Gemini 功能。Chrome auto-browse 和 Dreambeans 有美国上线记录。Playground 也列出印度，Project Genie 已扩展到更多国家，Google Health Premium 和 Home Premium 则各有地区和设备要求。[权益参考表及官方入口](docs/benefits-checklist.md)

- 到 [Google One AI 活动页](https://one.google.com/ai/activity) 查 AI credits 的余额、到期日和使用记录。[AI credits 购买页](https://one.google.com/ai/credits) 仅用于购买充值包。
- 到 [Gemini 用量页](https://gemini.google.com/usage) 查用量上限，并确认 **Extra usage**（超额计费）显示 **Off** 还是 **On**。
- 从 [Google Flow](https://flow.google.com/) 进入。旧地址 `labs.google/fx/tools/flow` 可能无法连接。
- [Gemini Notebook](https://notebook.google.com/) 原名 NotebookLM，`notebooklm.google.com` 会跳转到这里。符合条件的笔记本每本最多支持 600 个来源，空白笔记本可能只显示 `ULTRA` 徽标。
- Ultra 专属 Discord 邀请通常随欢迎邮件发出，Google One 权益页可能不显示。Flow 链接的是另一个公开的 [Google Labs Discord](https://discord.com/invite/googlelabs)。
- 如果美国 Google Payments 账号的 [Google One 权益页](https://one.google.com/benefits) 显示 Google Play Points Gold，只能在手机上的 Google Play 商店 App 里领取。

## 方式 B：用本地账本和自动提醒

`aistudio-credit-keeper` 用来登记每月 Cloud 额度，跟踪 12 个月到期日，默认打开 Google Builders Hub 的 Benefits 页面。可选用 Chrome DevTools Protocol（CDP）只读检查页面状态，也可通过 launchd、cron 或 GitHub Actions 设置提醒。

在仓库目录中使用 Python 3.9 或更新版本安装。核心功能只使用 Python 标准库。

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

`open` 默认打开 Google Builders Hub 的 Benefits 页面（`https://me.developers.google.com/benefits`）。用 `--target billing` 打开 AI Studio 账单页，`--target home` 打开 AI Studio 首页，`--target program` 前往 Google Developer Program。只需网址时，加上 `--no-browser`。确认领取成功后再执行 `record`。补录时请填写 Google 显示的发放日期。如果额度所属月份与发放月份不同，用 `--month` 指定额度所属月份。

```sh
aistudio-credit-keeper record --month 2024-02 --date 2024-02-29 --amount 10 --note "2 月额度"
aistudio-credit-keeper status --month 2024-02 --today 2025-02-01 --json
aistudio-credit-keeper ledger --active
```

`init` 也支持 `--plan ultra-5x`、`--plan ultra-20x` 和 `--plan custom --amount 15`。再次初始化会更新套餐设置并保留领取记录。同一个额度月份只能登记一次。`--renewal-day` 设置预计续期日，遇到天数较少的月份时取当月最后一天。`--expiring-days` 设置到期提醒窗口，默认为 30 天。

`status --strict` 在指定日期查不到所选月份的领取记录时返回退出码 2。普通状态查询即使有提醒也会返回 0。额度在满 12 个月当天视为到期，2 月 29 日发放的额度在次年 2 月 28 日到期。账本累计的是仍在有效期内的额度面值，实际未使用额度和账单余额可以在 AI Studio 查看。

账本默认保存在 `~/.config/aistudio-credit-keeper/ledger.json`。可使用 `AISTUDIO_CREDIT_KEEPER_DIR` 或 `--data-dir` 更换目录，命令行参数优先。备份 JSON 文件即可保留领取历史。

## 首次领取避坑清单（实机验证）

以下四步都使用订阅了 Google AI Pro 或 Ultra 且符合资格的同一个 Google 账号。

1. 接受 AI Studio 服务条款。[AI Studio 初始设置](https://aistudio.google.com/onboarding)
2. 加入 Google Developer Program，并关联 Google AI Pro 或 Ultra 订阅。[Google Developer Program](https://developers.google.com/program)
3. 创建或关联 Google Cloud Billing 账号。[AI Studio 账单页](https://aistudio.google.com/billing)
4. 打开 Google Builders Hub 的 Benefits 页面。在 **Monthly Gen AI & Cloud credits** 卡片中选择账单账号，勾选 **Always use this billing account**，再点击 **Apply**。每笔额度自发放日起 12 个月后到期。[Google Builders Hub Benefits](https://me.developers.google.com/benefits)

## 可选的 Chrome 只读检查

`open` 会打开领取页面。若要让工具读取页面状态提示，先安装可选的浏览器组件，再连接已经启用 DevTools 调试且登录了 AI Studio 的 Chrome。

```sh
python -m pip install -e ".[browser]"
aistudio-credit-keeper check --cdp-url http://127.0.0.1:9222 --json
```

使用 Chrome 的 `--remote-debugging-port=9222` 在本机回环地址启用远程调试。如果 Chrome 要求自定义用户数据目录，可通过 `--user-data-dir` 指定单独的目录，再手动登录。请勿公开调试端口，有权访问它的客户端可以控制浏览器会话。

页面检查会识别领取或登录提示，也可能显示带标签的余额或每月额度。如果 Builders Hub 找不到可用账单账号、AI Studio 跳转到初始设置页或要求启用预付费，或者 Google Developer Program 提示关联订阅，检查会返回 `setup_required`。页面文案、语言或布局变化可能导致结果为 `unknown`。

传入 `--cdp-url` 时，`check` 默认检查 Google Builders Hub 的 Benefits 页面，也支持与 `open` 相同的 `--target billing`、`--target home` 和 `--target program` 选项。如果本地没有领取记录，页面检查也没有识别到已领取状态，`--open-if-unclaimed` 会打开所选页面。

## 提醒设置

未领取提醒会附上 `check --target` 选定的页面链接，默认是 Builders Hub 的 Benefits 页面。独立的 GitHub Actions 工作流固定链接到该权益页。

`check --notify` 使用 macOS 通知中心或 Linux 的 `notify-send`。通过 `AISTUDIO_WEBHOOK_URL` 配置 Webhook，也可以用 `check --webhook-url` 临时指定地址。当月尚未登记领取，或有额度临近到期时，工具会向已配置的渠道发送提醒。桌面通知和 Webhook 可以同时启用。发送失败时退出码为 1。

通用 Webhook 接收包含 `text`、`title` 和 `status` 的 JSON POST。工具会为 Slack、Discord、飞书/Lark、钉钉和公共 ntfy 服务的标准地址转换消息格式。根据平台设置放行相应请求，也可以用转发服务处理请求签名或关键词。Bark 和自建 ntfy 可以通过转发服务接收通用 JSON，再转换成目标格式。向远程服务发送提醒时请使用 HTTPS。

### macOS launchd

```sh
mkdir -p "$HOME/Library/LaunchAgents"
aistudio-credit-keeper schedule --format launchd --day 1 --hour 9 --minute 0 \
  > "$HOME/Library/LaunchAgents/org.aistudio-credit-keeper.reminder.plist"
launchctl bootstrap "gui/$(id -u)" "$HOME/Library/LaunchAgents/org.aistudio-credit-keeper.reminder.plist"
```

### Cron

生成配置后，把输出的一行粘贴到 `crontab -e`。

```sh
aistudio-credit-keeper schedule --format cron --day 1 --hour 9 --minute 0
```

本地定时任务使用生成配置时选定的 Python 与账本目录。若需发送 Webhook，请在调度器的环境中设置地址。Linux 桌面通知需要访问已登录会话的通知服务。请选择每月 1 至 28 日以保证每个月都有提醒。

### GitHub Actions

把[独立工作流](templates/github-actions-reminder.yml)复制到仓库默认分支的 `.github/workflows/` 目录。它会在每月 1 日 UTC 09:00 运行，也支持手动触发。若希望提醒 Issue 仅自己可见，请使用私有仓库。设置仓库密钥 `AISTUDIO_WEBHOOK_URL` 后，工作流会向 HTTPS Webhook 发送提醒。未设置时，每个 UTC 月份创建一次 GitHub Issue。工作流独立运行，无需读取本地账本。

如需调整 UTC 调度时间，在提醒仓库中执行以下命令。

```sh
mkdir -p .github/workflows
aistudio-credit-keeper schedule --format github-actions --day 1 --hour 1 --minute 15 \
  > .github/workflows/aistudio-credit-reminder.yml
```

## 常见问题

**家庭共享成员能单独领 Cloud 额度吗？** 这笔额度由符合条件的主订阅者领取。成员仍可使用符合共享条件的权益，例如部分 Ultra 套餐包含的 YouTube Premium 家庭版。[Developer Program 权益问答](https://developers.google.com/profile/help/benefits)

**以前单买的 YouTube Premium 会自动停扣吗？** 先查套餐权益是否已激活，再查旧会员是否还会续费。Google 对已有订阅的激活规则有所不同。[Google One 权益](https://one.google.com/benefits) · [YouTube 付费会员](https://www.youtube.com/paid_memberships)

**为什么要求 Prepay 付费余额大于 $0？** 在 Prepay 付费余额为正时，AI Studio 会优先抵扣促销额度，再扣付费余额。两项金额均可在 AI Studio 查看。

**为什么需要手动领取？** Google 登录可能要求双重验证或通行密钥。你可以在已登录的浏览器中自行确认领取，工具负责提醒和记账。

## 安全与隐私

账本保存套餐设置、额度月份、发放日期、金额和可选备注。请勿在备注里填写敏感信息。工具不会保存或导出 Google 登录凭据、Cookie 和 API 密钥。浏览器检查的结果仅在本地显示。通知文本根据本地账本中的日期和金额生成。GitHub 工作流发送固定提醒，无需 Google 凭据。

使用提示词或 Skill 时，登录、设置账单账号和付款都由你在 Google 官方页面操作。Agent 的报告里也不应出现凭据或账号明细。

使用 MIT 许可证。
