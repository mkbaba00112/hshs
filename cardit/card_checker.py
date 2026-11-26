#!/usr/bin/env python3
"""
Cardit — Credit Card Checker (CLI)

Validates credit card numbers:
  * Luhn checksum
  * Card type detection (Visa / Mastercard / Amex / Discover / RuPay / JCB /
    Diners Club / UnionPay / Elo / Troy)
  * Card number length check per card type
  * Expiry date check (must be current month or later)
  * CVV check (3 digits; 3 or 4 for Visa)

Usage (single card):
  python3 card_checker.py 4111111111111111
  python3 card_checker.py 4111111111111111 --expiry 12/28 --cvv 123
  python3 card_checker.py 4111 1111 1111 1111 --expiry 12/28 --cvv 123 --json

Usage (interactive REPL):
  python3 card_checker.py
  cardit> 4111111111111111 12/28 123
  cardit> q

Usage (bulk from file, one card per line):
  python3 card_checker.py --file cards.txt
  # Each line: <card> [expiry] [cvv]   (# for comments, blank lines skipped)

Exit codes: 0 = valid, 1 = invalid, 2 = usage error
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
    if p2 == "36" or "3056" <= p4 <= "3058":
        return "Diners Club", (14,)
    if p2 == "62":
        return "UnionPay", (16,)
    if p2 == "95":
        return "Elo", (16,)
    if p2 == "90":
        return "Troy", (16,)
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
    luhn_check = {
        "ok": luhn_ok,
        "message": "Luhn checksum valid" if luhn_ok else "Luhn checksum INVALID",
    }
    if not luhn_ok and len(raw) >= 2:
        hint = luhn_check_digit(raw[:-1])
        if hint is not None:
            luhn_check["hint"] = f"Luhn checksum INVALID — correct last digit would be {hint}"
        else:
            luhn_check["hint"] = luhn_check["message"]
    result["checks"]["luhn"] = luhn_check

    if expiry is not None:
        ok, msg = check_expiry(expiry)
        expiry_check = {"ok": ok, "message": msg}
        if ok:
            months = expiry_months_left(expiry)
            if months is not None:
                expiry_check["months_left"] = months
        result["checks"]["expiry"] = expiry_check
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
        hint = check.get("hint")
        if hint:
            print(f"             {dim(hint)}")
        months = check.get("months_left")
        if months is not None:
            print(f"             {dim(f'{months} months left')}")

    print(c("-" * 56, "1"))
    if r["valid"]:
        print(c("  OVERALL   : PASS — valid card number", "1"))
    else:
        print(c("  OVERALL   : FAIL — invalid card number", "1"))
    print(c("=" * 56, "1"))


def _parse_line(line):
    parts = line.split()
    number = parts[0] if parts else ""
    expiry = parts[1] if len(parts) > 1 else None
    cvv = parts[2] if len(parts) > 2 else None
    return number, expiry, cvv


def run_repl():
    print(c("Cardit interactive mode. Type a card number (optionally: expiry cvv), or 'q' to quit.", "1"))
    while True:
        try:
            line = input("cardit> ").strip()
        except (EOFError, KeyboardInterrupt):
            print()
            break
        if not line:
            continue
        if line.lower() in ("q", "quit", "exit"):
            break
        number, expiry, cvv = _parse_line(line)
        r = check_card(number, expiry, cvv)
        print_report(r)
    return 0


def run_file(path):
    try:
        with open(path) as f:
            lines = f.readlines()
    except OSError as e:
        print(red(f"Error reading {path}: {e}"))
        return 1

    total = 0
    valid = 0
    for raw_line in lines:
        line = raw_line.strip()
        if not line or line.startswith("#"):
            continue
        number, expiry, cvv = _parse_line(line)
        r = check_card(number, expiry, cvv)
        total += 1
        if r["valid"]:
            valid += 1
        status = green("VALID  ") if r["valid"] else red("INVALID")
        print(f"{status}  {format_number(r['number'], r['card_type'])}  ({r['card_type'] or 'Unknown'})")

    print(c(f"\nSummary: {valid}/{total} valid", "1"))
    return 0


def main():
    parser = argparse.ArgumentParser(
        description="Cardit — credit card checker (Luhn, card type, expiry, CVV)"
    )
    parser.add_argument("card_number", nargs="?", help="Card number (spaces/hyphens allowed)")
    parser.add_argument("--expiry", "-e", help="Expiry date MM/YY (e.g. 12/28)")
    parser.add_argument("--cvv", "-c", help="CVV code (3 or 4 digits)")
    parser.add_argument("--json", action="store_true", help="Print machine-readable JSON")
    parser.add_argument("--file", "-f", help="Read card numbers from a file (one per line)")
    args = parser.parse_args()

    if args.file:
        return run_file(args.file)
    if not args.card_number:
        return run_repl()

    r = check_card(args.card_number, args.expiry, args.cvv)
    if args.json:
        print(json.dumps(r, indent=2))
    else:
        print_report(r)
    return 0 if r["valid"] else 1


if __name__ == "__main__":
    sys.exit(main())
