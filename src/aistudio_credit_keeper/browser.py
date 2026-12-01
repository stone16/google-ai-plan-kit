import re
import webbrowser
from contextlib import suppress
from urllib.parse import urlsplit


PAGES = {
    "benefits": "https://me.developers.google.com/benefits",
    "billing": "https://aistudio.google.com/billing",
    "home": "https://aistudio.google.com/",
    "program": "https://developers.google.com/program",
}
DEFAULT_TARGET = "benefits"

_SIGNALS = {
    "login_required": (
        r"sign in (?:to continue to|to) (?:google )?ai studio",
        r"sign in with (?:your )?google account",
        r"sign in to continue",
    ),
    "setup_required": (
        r"prepay billing is required for this account",
        r"set up prepay",
        r"link your google ai pro or ultra plan",
        r"join the program",
        r"first set up a google cloud billing account",
        r"no billing accounts available",
        r"create google cloud billing account",
    ),
    "claimed": (
        r"(?:already|successfully) claimed",
        r"(?<!no )(?<!no monthly )(?:monthly )?credits? (?:have been |has been )?claimed",
        r"you(?:'ve| have)? claimed (?:this month|your (?:monthly )?credits?)",
    ),
    "claimable": (
        r"claim (?:your )?(?:monthly )?(?:\$\d+(?:\.\d{2})? )?credits?",
        r"(?:monthly |developer program )credits? (?:are )?available to claim",
        r"redeem (?:your |monthly |your monthly )credits?",
        r"monthly gen ai & cloud credits",
    ),
}
_DOLLAR_AMOUNT = r"\$\s*\d+(?:,\d{3})*(?:\.\d{1,2})?"
_BALANCE = re.compile(
    r"\b(?:(?:available|remaining|promotional|credit|prepay|paid|cash)\s+)*balance\b"
    rf"\s*:?\s*(?:USD?\s*)?({_DOLLAR_AMOUNT})(?![\d.,])"
    rf"|({_DOLLAR_AMOUNT})\s+(?:eligible\s+gcp\s+credits|credits?\s+balance|monthly gen ai & cloud credits)\b",
    re.IGNORECASE,
)


def open_claim_page(target=DEFAULT_TARGET):
    return webbrowser.open(PAGES[target])


def classify_page_text(text: str):
    normalized = " ".join(text.casefold().replace("’", "'").split())
    balance = _BALANCE.search(normalized)
    balance_hint = (balance[1] or balance[2]).replace(" ", "") if balance else None
    for status, patterns in _SIGNALS.items():
        signals = []
        for pattern in patterns:
            match = re.search(r"\b(?:" + pattern + r")\b", normalized)
            if match:
                signals.append(match[0])
        if signals:
            return {"status": status, "signals": signals, "balance_hint": balance_hint}
    return {"status": "unknown", "signals": [], "balance_hint": balance_hint}


def _inspection_hint(message):
    return {**classify_page_text(""), "hint": message}


def _page_route(url):
    parts = urlsplit(url)
    host = parts.netloc.lower()
    path = parts.path.rstrip("/")
    if host == "aistudio.google.com":
        path = re.sub(r"^/u/[0-9]+(?=/|$)", "", path)
    return parts.scheme, host, path


def inspect_via_cdp(cdp_url: str, url: str, timeout_ms: int = 5_000):
    if url not in PAGES.values():
        return _inspection_hint("Choose an official Google AI Studio, Developer Program, or Builders Hub page.")
    route = _page_route(url)
    try:
        from playwright.sync_api import sync_playwright
    except ImportError:
        return _inspection_hint('Install optional browser support with pip install -e ".[browser]".')

    try:
        with sync_playwright() as runtime:
            browser = runtime.chromium.connect_over_cdp(cdp_url, timeout=timeout_ms)
            if not browser.contexts:
                return _inspection_hint("Sign in to AI Studio in the Chrome profile exposed through CDP.")
            for context in browser.contexts:
                for page in context.pages:
                    if _page_route(page.url) == route:
                        return _inspect_page(page, timeout_ms, route[1])
            page = browser.contexts[0].new_page()
            try:
                page.goto(url, wait_until="domcontentloaded", timeout=timeout_ms)
                return _inspect_page(page, timeout_ms, route[1])
            finally:
                with suppress(Exception):
                    page.close()
    except Exception:
        return _inspection_hint(
            "Could not inspect Chrome. Start Chrome with remote debugging enabled on localhost, "
            "sign in to AI Studio, and verify --cdp-url and the selected page."
        )


def _inspect_page(page, timeout_ms, expected_host):
    scheme, host, path = _page_route(page.url)
    if scheme == "https" and host == "accounts.google.com":
        return {"status": "login_required", "signals": ["Google sign-in page"], "balance_hint": None}
    if scheme != "https" or host != expected_host:
        return _inspection_hint("The selected page redirected away from its expected Google site.")
    if host == "aistudio.google.com" and path == "/onboarding":
        return {"status": "setup_required", "signals": ["AI Studio onboarding page"], "balance_hint": None}
    return classify_page_text(page.locator("body").inner_text(timeout=timeout_ms))
