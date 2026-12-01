import re
import webbrowser
from contextlib import suppress
from urllib.parse import urlsplit


PAGES = {"billing": "https://aistudio.google.com/billing", "home": "https://aistudio.google.com/"}

_SIGNALS = {
    "login_required": (
        r"sign in (?:to continue to|to) (?:google )?ai studio",
        r"sign in with (?:your )?google account",
        r"sign in to continue",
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
    ),
}
_BALANCE = re.compile(
    r"\b(?:(?:available|remaining|promotional|credit|prepay|paid|cash)\s+)*balance\b"
    r"\s*:?\s*(?:USD?\s*)?(\$\s*\d+(?:,\d{3})*(?:\.\d{2})?)(?![\d.,])",
    re.IGNORECASE,
)


def open_claim_page(target="billing"):
    return webbrowser.open(PAGES[target])


def classify_page_text(text: str):
    normalized = " ".join(text.casefold().replace("’", "'").split())
    balance = _BALANCE.search(normalized)
    balance_hint = balance[1].replace(" ", "") if balance else None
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
    return parts.scheme, parts.netloc.lower(), parts.path.rstrip("/")


def inspect_via_cdp(cdp_url: str, url: str, timeout_ms: int = 5_000):
    if url not in PAGES.values():
        return _inspection_hint("Choose an official Google AI Studio page.")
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
                    if _page_route(page.url) == _page_route(url):
                        return _inspect_page(page, timeout_ms)
            page = browser.contexts[0].new_page()
            try:
                page.goto(url, wait_until="domcontentloaded", timeout=timeout_ms)
                return _inspect_page(page, timeout_ms)
            finally:
                with suppress(Exception):
                    page.close()
    except Exception:
        return _inspection_hint(
            "Could not inspect Chrome. Start Chrome with remote debugging enabled on localhost, "
            "sign in to AI Studio, and verify --cdp-url and the billing page."
        )


def _inspect_page(page, timeout_ms):
    scheme, host, _ = _page_route(page.url)
    if scheme == "https" and host == "accounts.google.com":
        return {"status": "login_required", "signals": ["Google sign-in page"], "balance_hint": None}
    if scheme != "https" or host != "aistudio.google.com":
        return _inspection_hint("The billing page redirected away from Google AI Studio.")
    return classify_page_text(page.locator("body").inner_text(timeout=timeout_ms))
