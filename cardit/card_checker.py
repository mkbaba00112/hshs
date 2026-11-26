#!/usr/bin/env python3
"""
Cardit — Credit Card Checker (CLI)

Validates credit card numbers:
  * Luhn checksum
  * Card type detection (Visa / Mastercard / Amex / Discover / RuPay / JCB / Diners Club)
  * Card number length check per card type
  * Expiry date check (must be current month or later)
  * CVV check (3 digits; 3 or 4 for Visa)

Usage:
  python3 card_checker.py 4111111111111111
  python3 card_checker.py 4111111111111111 --expiry 12/28 --cvv 123
  python3 card_checker.py 4111 1111 1111 1111 --expiry 12/28 --cvv 123 --json
"""

import argparse
import json
import re
import sys
from datetime import datetime

USE_COLOR = sys.stdout.isatty()


def c(text, code):
    return f"\033[{code}m{text}\033[0m" if USE_COLOR else text


def green(t):
    return c(t, "1;32")


def red(t):
    return c(t, "1;31")


def yellow(t):
    return c(t, "1;33")


def cyan(t):
    return c(t, "1;36")


def dim(t):
    return c(t, "2")


# ---------------------------------------------------------------------------
# Card type detection (BIN / prefix based)
# ---------------------------------------------------------------------------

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
    if p4 == "36" or "3056" <= p4 <= "3058":
        return "Diners Club", (14,)
    return None, None


# ---------------------------------------------------------------------------
# Validation checks
# ---------------------------------------------------------------------------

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


def check_card(number, expiry=None, cvv=None):
    """Run all checks. Returns a dict with 'valid' and per-check results."""
    raw = re.sub(r"\D", "", number or "")
    result = {
        "number": raw,
        "card_type": None,
        "valid": False,
        "checks": {},
    }
    if not raw:
        result["checks"]["number"] = {"ok": False, "message": "Empty card number"}
        return result

    card_type, valid_lengths = detect_card_type(raw)
    result["card_type"] = card_type

    if card_type:
        result["checks"]["length"] = {
            "ok": len(raw) in valid_lengths,
            "message": f"Expected {', '.join(str(v) for v in valid_lengths)} digits, got {len(raw)}",
        }
    else:
        result["checks"]["length"] = {
            "ok": False,
            "message": "Unknown card type (no matching BIN prefix)",
        }

    luhn_ok = luhn_valid(raw)
    result["checks"]["luhn"] = {
        "ok": luhn_ok,
        "message": "Luhn checksum valid" if luhn_ok else "Luhn checksum INVALID",
    }

    if expiry is not None:
        ok, msg = check_expiry(expiry)
        result["checks"]["expiry"] = {"ok": ok, "message": msg}
    if cvv is not None:
        ok, msg = check_cvv(cvv, card_type)
        result["checks"]["cvv"] = {"ok": ok, "message": msg}

    result["valid"] = luhn_ok and result["checks"]["length"]["ok"] and all(
        ch["ok"] for ch in result["checks"].values()
    )
    return result


# ---------------------------------------------------------------------------
# Reporting
# ---------------------------------------------------------------------------

def print_report(r):
    print(c("\n" + "=" * 56, "1"))
    print(c("   CARDIT — CREDIT CARD CHECKER", "1"))
    print(c("=" * 56, "1"))
    print()

    print(c("Card number :", "1") + " " + format_number(r["number"], r["card_type"]))
    print(c("Card type   :", "1") + " " + (r["card_type"] or "Unknown (no BIN match)"))
    print(c("-" * 56, "1"))

    for name, check in r["checks"].items():
        if check["ok"]:
            print(f"  {green('[PASS]')} {name:<10} {check['message']}")
        else:
            print(f"  {red('[FAIL]')} {name:<10} {check['message']}")

    print(c("-" * 56, "1"))
    if r["valid"]:
        print(c("  OVERALL   : PASS — valid card number", "1"))
    else:
        print(c("  OVERALL   : FAIL — invalid card number", "1"))
    print(c("=" * 56, "1"))


def main():
    parser = argparse.ArgumentParser(
        description="Cardit — credit card checker (Luhn, card type, expiry, CVV)"
    )
    parser.add_argument("card_number", help="Card number (spaces/hyphens allowed)")
    parser.add_argument("--expiry", "-e", help="Expiry date MM/YY (e.g. 12/28)")
    parser.add_argument("--cvv", "-c", help="CVV code (3 or 4 digits)")
    parser.add_argument("--json", action="store_true", help="Print machine-readable JSON")
    args = parser.parse_args()

    r = check_card(args.card_number, args.expiry, args.cvv)

    if args.json:
        print(json.dumps(r, indent=2))
    else:
        print_report(r)

    sys.exit(0 if r["valid"] else 1)


if __name__ == "__main__":
    main()
