"""Core card validation logic shared across Cardit modules.

Keeping these here avoids circular imports between card_checker and
generator, which both depend on the core validation functions.
"""

import re
from datetime import datetime


def detect_card_type(number):
    """Return (card_type, tuple_of_valid_lengths) or (None, None)."""
    n = number
    p2 = n[:2]
    p4 = n[:4]
    p5 = n[:5]

    if n.startswith("4"):
        return "Visa", (13, 16)
    if p2 in ("51", "52", "53", "54", "55"):
        return "Mastercard", (16,)
    if n.startswith("2") and p5.isdigit() and 22210 <= int(p5) <= 27207:
        return "Mastercard", (16,)
    if p2 in ("34", "37"):
        return "American Express", (15,)
    if p4 == "6011" or p4.startswith("65") or (p4.startswith("64") and p4[2:] >= "44"):
        return "Discover", (16,)
    if p2 in ("81", "82"):
        return "RuPay", (16,)
    if p4.startswith("35") and "3528" <= p4 <= "3589":
        return "JCB", (16,)
    if p2 == "36" or "3056" <= p4 <= "3058":
        return "Diners Club", (14,)
    if p2 == "62":
        return "UnionPay", (16,)
    if p2 == "95":
        return "Elo", (16,)
    if p2 == "90":
        return "Troy", (16,)
    return None, None


def luhn_valid(number):
    """Luhn (mod-10) checksum. number must be digits only."""
    total = 0
    for i, ch in enumerate(reversed(number)):
        d = int(ch)
        if i % 2 == 1:
            d *= 2
            if d > 9:
                d -= 9
        total += d
    return total % 10 == 0


def luhn_check_digit(base):
    """Return the check digit that makes base + digit Luhn-valid, or None."""
    for d in range(10):
        if luhn_valid(base + str(d)):
            return d
    return None


def check_expiry(expiry):
    """Validate MM/YY expiry. Returns (ok, message)."""
    e = expiry.strip().replace("-", "/").replace(" ", "")
    if re.fullmatch(r"\d{2}/\d{2}", e):
        mm, yy = e.split("/")
    elif re.fullmatch(r"\d{4}", e):
        mm, yy = e[:2], e[2:]
    else:
        return False, "Expiry format must be MM/YY (e.g. 12/28)"
    if not 1 <= int(mm) <= 12:
        return False, f"Month must be 01-12 (got {mm})"
    year = 2000 + int(yy)
    now = datetime.now()
    if year < now.year or (year == now.year and int(mm) < now.month):
        return False, f"Expiry {e} is in the past"
    return True, f"Expiry {e} is valid (not expired)"


def expiry_months_left(expiry):
    """Return months until expiry, or None if unparseable/past."""
    e = expiry.strip().replace("-", "/").replace(" ", "")
    if re.fullmatch(r"\d{2}/\d{2}", e):
        mm, yy = e.split("/")
    elif re.fullmatch(r"\d{4}", e):
        mm, yy = e[:2], e[2:]
    else:
        return None
    if not 1 <= int(mm) <= 12:
        return None
    year = 2000 + int(yy)
    now = datetime.now()
    if year < now.year or (year == now.year and int(mm) < now.month):
        return None
    return (year - now.year) * 12 + (int(mm) - now.month)


def check_cvv(cvv, card_type):
    """CVV must be 3 digits, or 3-4 digits for Visa. Returns (ok, message)."""
    cvv = cvv.strip()
    if not re.fullmatch(r"\d{3,4}", cvv):
        return False, "CVV must be 3 or 4 digits"
    if card_type == "Visa":
        return True, "CVV format valid"
    if len(cvv) != 3:
        return False, f"CVV must be exactly 3 digits for {card_type or 'this card type'}"
    return True, "CVV format valid"


def format_number(number, card_type):
    """Format a card number for display (4-4-4-4, or 4-6-5 for Amex)."""
    if card_type == "American Express":
        return f"{number[:4]} {number[4:10]} {number[10:]}"
    return " ".join(number[i:i + 4] for i in range(0, len(number), 4))
