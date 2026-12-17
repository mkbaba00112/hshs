"""Fetch web pages through Tor and extract card-like records.

``fetch_via_tor`` pulls a URL through the local Tor SOCKS5 proxy (default
``127.0.0.1:9050``); ``extract_card_records`` parses card numbers out of the
returned HTML/text and keeps only Luhn-valid ones, enriched with BIN data
via :mod:`cardit.dataset`.

Scraped records are *test* data — they come from whatever public page you
point at them, and every number is validated before it enters the dataset.
"""

import re

from cardit.core import luhn_valid
from cardit.dataset import enrich

DEFAULT_SOCKS_PORT = 9050

# Card-number-ish token: 13-19 digits, either contiguous or in 4-8 digit
# groups separated by single spaces/hyphens (e.g. "4242 4242 4242 4242",
# "3782 822463 10005"). Grouped form avoids swallowing neighbouring numbers.
_CARD_TOKEN = r"\d{13,19}|(?:\d{4,8}[ -]){1,3}\d{4,8}"
# A triple: number | expiry | cvv (pipe, comma, or whitespace separated).
_TRIPLE_RE = re.compile(
    rf"\b({_CARD_TOKEN})\s*[|,]\s*(\d{{1,2}}[/-]\d{{2,4}})\s*[|,]\s*(\d{{3,4}})\b"
)
# A bare card number (13-19 digits, spaces/hyphens allowed inside).
_BARE_RE = re.compile(rf"\b{_CARD_TOKEN}\b")
_TAG_RE = re.compile(r"<[^>]+>")


def fetch_via_tor(url, socks_port=DEFAULT_SOCKS_PORT, timeout=60):
    """Fetch ``url`` through the Tor SOCKS5 proxy. Returns response text.

    Raises ``requests.RequestException`` on network/HTTP errors.
    """
    import requests  # lazy: only needed for scraping

    proxies = {
        "http": f"socks5h://127.0.0.1:{socks_port}",
        "https": f"socks5h://127.0.0.1:{socks_port}",
    }
    r = requests.get(
        url,
        proxies=proxies,
        timeout=timeout,
        headers={"User-Agent": "Cardit/1.0 (card dataset scraper)"},
    )
    r.raise_for_status()
    return r.text


def _strip_html(text):
    """Best-effort HTML -> text (bs4 when available, regex fallback)."""
    try:
        from bs4 import BeautifulSoup  # type: ignore[import-not-found]
        return BeautifulSoup(text, "html.parser").get_text(" ")
    except ImportError:
        return _TAG_RE.sub(" ", text)


def extract_card_records(text):
    """Extract card-like records from HTML/text.

    Recognises ``number|exp|cvv`` triples (any separator) and bare card
    numbers. Only Luhn-valid numbers are kept. Returns a list of dicts:
    ``{number, expiry?, cvv?}``.
    """
    plain = _strip_html(text)
    found = []
    seen = set()
    for m in _TRIPLE_RE.finditer(plain):
        num = "".join(ch for ch in m.group(1) if ch.isdigit())
        if num not in seen and luhn_valid(num):
            seen.add(num)
            found.append({"number": num, "expiry": m.group(2), "cvv": m.group(3)})
    for m in _BARE_RE.finditer(plain):
        num = "".join(ch for ch in m.group(0) if ch.isdigit())
        if 13 <= len(num) <= 19 and num not in seen and luhn_valid(num):
            seen.add(num)
            found.append({"number": num})
    return found


def scrape_dataset(url, socks_port=DEFAULT_SOCKS_PORT, seed=None, timeout=60):
    """Fetch ``url`` via Tor and turn every valid card found into a full
    dataset record (BIN-enriched: brand, issuer, country, address, ...)."""
    import random
    from cardit.dataset import make_record

    html = fetch_via_tor(url, socks_port=socks_port, timeout=timeout)
    rng = random.Random(seed)
    records = []
    for rec in extract_card_records(html):
        record = make_record(rng=rng, number=rec["number"],
                             note=f"scraped from {url}")
        if rec.get("expiry"):
            record["expiry"] = rec["expiry"]
        if rec.get("cvv"):
            record["cvv"] = rec["cvv"]
        records.append(record)
    return records
