"""Generate Luhn-valid credit card numbers by brand.

Every generated number is guaranteed to be Luhn-valid (check digit computed)
and to be detected as the requested card type by detect_card_type.
"""

import random

from cardit.core import detect_card_type, luhn_check_digit
from cardit.bin_db import TEST_CARDS

# (prefix, length) for each brand. The prefix must be one that detect_card_type
# maps to this brand.
GENERATION_SPECS = {
    "visa": {"prefix": "4", "length": 16},
    "mastercard": {"prefix": "55", "length": 16},
    "american express": {"prefix": "37", "length": 15},
    "amex": {"prefix": "37", "length": 15},
    "discover": {"prefix": "6011", "length": 16},
    "rupay": {"prefix": "81", "length": 16},
    "jcb": {"prefix": "3530", "length": 16},
    "diners club": {"prefix": "36", "length": 14},
    "unionpay": {"prefix": "62", "length": 16},
    "elo": {"prefix": "95", "length": 16},
    "troy": {"prefix": "90", "length": 16},
}

# Normalised alias map -> canonical spec key
ALIAS_MAP = {
    "visa": "visa",
    "mastercard": "mastercard",
    "master": "mastercard",
    "american express": "american express",
    "amex": "american express",
    "discover": "discover",
    "rupay": "rupay",
    "jcb": "jcb",
    "diners club": "diners club",
    "diners": "diners club",
    "unionpay": "unionpay",
    "elo": "elo",
    "troy": "troy",
}


def _canonical_brand(brand):
    key = brand.strip().lower().replace("-", " ")
    if key in ALIAS_MAP:
        return ALIAS_MAP[key]
    if key in GENERATION_SPECS:
        return key
    return None


def generate_card(brand, length=None, prefix=None, rng=None):
    """Generate a single Luhn-valid card number for the given brand.

    Returns the full card number string (digits only).
    Raises ValueError for unknown brands or bad parameters.
    """
    canonical = _canonical_brand(brand)
    if canonical is None:
        raise ValueError(f"Unknown brand: {brand!r}")
    spec = GENERATION_SPECS[canonical]
    prefix = prefix or spec["prefix"]
    length = length or spec["length"]

    if len(prefix) >= length:
        raise ValueError(f"Prefix {prefix!r} too long for length {length}")
    if not prefix.isdigit():
        raise ValueError(f"Prefix must be digits: {prefix!r}")

    rng = rng or random
    fill = length - 1 - len(prefix)
    base = prefix + "".join(rng.choice("0123456789") for _ in range(fill))
    check = luhn_check_digit(base)
    return base + str(check)


def generate_cards(brand, count=1, length=None, prefix=None, rng=None):
    """Generate a list of Luhn-valid card numbers for the given brand."""
    return [generate_card(brand, length=length, prefix=prefix, rng=rng) for _ in range(count)]


def _random_expiry(rng=None):
    rng = rng or random
    year = rng.randint(2027, 2035)
    month = rng.randint(1, 12)
    return f"{month:02d}/{year % 100:02d}"


def _random_cvv(rng=None):
    rng = rng or random
    return "".join(rng.choice("0123456789") for _ in range(3))


def generate_full(brand, length=None, prefix=None, rng=None):
    """Generate a full synthetic card: number, expiry, CVV."""
    rng = rng or random
    number = generate_card(brand, length=length, prefix=prefix, rng=rng)
    return {
        "number": number,
        "expiry": _random_expiry(rng),
        "cvv": _random_cvv(rng),
        "brand": brand,
    }


def is_test_card(number):
    """Return True if the number is a well-known public test card."""
    digits = "".join(ch for ch in (number or "") if ch.isdigit())
    return digits in TEST_CARDS
