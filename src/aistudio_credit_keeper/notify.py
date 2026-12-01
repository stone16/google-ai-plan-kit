import json
import subprocess
import sys
from http.client import HTTPException
from urllib.error import URLError
from urllib.parse import unquote, urlsplit
from urllib.request import HTTPRedirectHandler, Request, build_opener


class _NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


urlopen = build_opener(_NoRedirect()).open

_MAC_SCRIPT = """on run argv
    display notification (item 2 of argv) with title (item 1 of argv)
end run"""


def send_desktop(title, text, platform=None):
    platform = platform or sys.platform
    if platform == "darwin":
        command = ["osascript", "-e", _MAC_SCRIPT, "--", title, text]
    elif platform.startswith("linux"):
        command = ["notify-send", "--", title, text]
    else:
        raise RuntimeError("Desktop notifications require macOS or Linux.")
    try:
        subprocess.run(command, check=True, capture_output=True, timeout=10)
    except (OSError, subprocess.SubprocessError):
        raise RuntimeError("Desktop notification failed. Check the local notification service.") from None


def _webhook_request(url, payload):
    parts = urlsplit(url)
    if parts.scheme not in ("http", "https") or not parts.hostname or parts.username is not None:
        raise ValueError
    host = parts.hostname
    text = payload["text"]
    if host in ("hooks.slack.com", "hooks.slack-gov.com"):
        return url, {"text": text}
    if host in ("discord.com", "discordapp.com", "canary.discord.com", "ptb.discord.com"):
        return url, {"content": text}
    if host in ("open.feishu.cn", "open.larksuite.com"):
        return url, {"msg_type": "text", "content": {"text": text}}
    if host == "oapi.dingtalk.com":
        return url, {"msgtype": "text", "text": {"content": text}}
    if host == "ntfy.sh" and parts.path.strip("/"):
        return parts._replace(path="/").geturl(), {
            "topic": unquote(parts.path.strip("/")), "message": text, "title": payload["title"],
        }
    return url, payload


def send_webhook(url, payload):
    try:
        destination, body = _webhook_request(url, payload)
        request = Request(
            destination, data=json.dumps(body).encode("utf-8"),
            headers={"Content-Type": "application/json"}, method="POST",
        )
        with urlopen(request, timeout=10) as response:
            host = urlsplit(destination).hostname
            if host == "oapi.dingtalk.com":
                if json.loads(response.read(16_384)).get("errcode") != 0:
                    raise ValueError
            elif host in ("open.feishu.cn", "open.larksuite.com"):
                result = json.loads(response.read(16_384))
                if result.get("code", result.get("StatusCode")) != 0:
                    raise ValueError
    except (HTTPException, OSError, URLError, ValueError, AttributeError):
        raise RuntimeError("Webhook delivery failed. Check the configured endpoint and its permissions.") from None
