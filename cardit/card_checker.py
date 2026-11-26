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
  * BIN lookup (issuer / country / bank / card type / currency)
  * Test-card detection + risk label

Commands:
  check     Validate a single card (default)
  generate  Generate Luhn-valid cards by brand
  bin       Look up BIN details for a prefix
  pay       Charge a card via Stripe (or do a $1 live check)

Examples:
  python3 card_checker.py 4111111111111111
  python3 cardit 4111111111111111 --expiry 12/28 --cvv 123
  python3 cardit generate --brand visa --count 5
  python3 cardit bin 411111
  python3 cardit pay 4111111111111111 --expiry 12/28 --cvv 123 --amount 100
  python3 cardit --file cards.txt

Exit codes: 0 = valid, 1 = invalid, 2 = usage error
"""

import argparse
import json
import re
import sys
from datetime import datetime

from cardit.bin_db import lookup_bin, lookup_bin_for_number
from cardit.core import (
    check_cvv,
    check_expiry,
    detect_card_type,
    expiry_months_left,
    format_number,
    luhn_check_digit,
    luhn_valid,
)
from cardit.generator import generate_cards, generate_full, is_test_card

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
# Validation helpers (re-exported from core for a stable public API)
# ---------------------------------------------------------------------------

def mask_number(number, card_type=None):
    """Mask a card number, keeping the last 4 digits (xxxx xxxx xxxx 1234)."""
    digits = "".join(ch for ch in (number or "") if ch.isdigit())
    if not digits:
        return "•••• •••• •••• ••••"
    if len(digits) <= 4:
        return "•••• " + digits
    if card_type == "American Express":
        return f"•••• •••••• •••• {digits[-4:]}"
    groups = [digits[i:i + 4] for i in range(0, len(digits), 4)]
    masked = ["••••"] * (len(groups) - 1) + [groups[-1]]
    return " ".join(masked)


def compute_risk(result):
    """Return a short risk label for a check result."""
    if result.get("is_test_card"):
        return "test card (public)"
    luhn = result["checks"].get("luhn", {})
    if not luhn.get("ok", False):
        return "invalid checksum"
    if result["card_type"] is None:
        return "unknown brand"
    return "ok"


def check_card(number, expiry=None, cvv=None, name=None, address=None):
    """Run all checks. Returns a dict with 'valid' and per-check results."""
    raw = re.sub(r"\D", "", number or "")
    result = {
        "number": raw,
        "card_type": None,
        "valid": False,
        "checks": {},
        "is_test_card": False,
        "bin": None,
        "risk": None,
    }
    if not raw:
        result["checks"]["number"] = {"ok": False, "message": "Empty card number"}
        result["risk"] = compute_risk(result)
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

    # BIN lookup + test-card detection
    result["is_test_card"] = is_test_card(raw)
    result["bin"] = lookup_bin_for_number(raw)

    result["valid"] = luhn_ok and result["checks"]["length"]["ok"] and all(
        ch["ok"] for ch in result["checks"].values()
    )
    result["risk"] = compute_risk(result)
    if name is not None:
        result["name"] = name.strip()
    if address is not None:
        result["address"] = address.strip()
    return result


# ---------------------------------------------------------------------------
# Reporting
# ---------------------------------------------------------------------------

def print_report(r, mask=False, show_bin=True):
    print(c("\n" + "=" * 56, "1"))
    print(c("   CARDIT — CREDIT CARD CHECKER", "1"))
    print(c("=" * 56, "1"))
    print()

    if mask:
        print(c("Card number :", "1") + " " + mask_number(r["number"], r["card_type"]))
    else:
        print(c("Card number :", "1") + " " + format_number(r["number"], r["card_type"]))
    print(c("Card type   :", "1") + " " + (r["card_type"] or "Unknown (no BIN match)"))
    if r.get("name"):
        print(c("Card holder :", "1") + " " + r["name"])
    if r.get("address"):
        print(c("Address     :", "1") + " " + r["address"])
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

    bin_data = r.get("bin")
    if show_bin and bin_data:
        print(c("-" * 56, "1"))
        print(c("  BIN DETAILS", "1"))
        print(f"  BIN        : {bin_data['bin']}")
        print(f"  Issuer     : {bin_data['issuer']}")
        print(f"  Country    : {bin_data['country']} ({bin_data['country_code']})")
        print(f"  Card type  : {bin_data['card_type']} ({bin_data['category']})")
        print(f"  Currency   : {bin_data['currency']}")

    print(c("-" * 56, "1"))
    risk = r.get("risk")
    if risk == "ok":
        risk_str = green("ok")
    elif risk and "test" in risk:
        risk_str = yellow(risk)
    elif risk:
        risk_str = red(risk)
    else:
        risk_str = dim("n/a")
    print(f"  Risk      : {risk_str}")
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


def run_file(path, csv_out=None):
    try:
        with open(path) as f:
            lines = f.readlines()
    except OSError as e:
        print(red(f"Error reading {path}: {e}"))
        return 1

    total = 0
    valid = 0
    rows = []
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
        rows.append({
            "number": r["number"],
            "card_type": r["card_type"],
            "valid": r["valid"],
            "risk": r.get("risk"),
        })

    print(c(f"\nSummary: {valid}/{total} valid", "1"))
    if csv_out:
        try:
            with open(csv_out, "w") as f:
                f.write("number,card_type,valid,risk\n")
                for row in rows:
                    f.write(f"{row['number']},{row['card_type']},{row['valid']},{row['risk']}\n")
            print(c(f"\nCSV written to {csv_out}", "1"))
        except OSError as e:
            print(red(f"Error writing CSV: {e}"))
    return 0


def run_generate(args):
    try:
        if args.full:
            for _ in range(args.count):
                card = generate_full(args.brand, length=args.length, prefix=args.prefix)
                if args.json:
                    print(json.dumps(card))
                else:
                    print(f"{card['number']}  exp={card['expiry']}  cvv={card['cvv']}  ({card['brand']})")
        else:
            cards = generate_cards(args.brand, count=args.count, length=args.length, prefix=args.prefix)
            if args.json:
                print(json.dumps(cards))
            else:
                for c in cards:
                    print(c)
    except ValueError as e:
        print(red(f"Error: {e}"))
        return 1
    return 0


def run_bin(args):
    result = lookup_bin(args.bin)
    if result is None:
        print(c("No BIN match for", "1") + f" {args.bin}")
        return 1
    if args.json:
        print(json.dumps(result, indent=2))
    else:
        print(c("BIN DETAILS", "1"))
        print(f"  BIN        : {result['bin']}")
        print(f"  Brand      : {result['brand']}")
        print(f"  Type       : {result['card_type']}")
        print(f"  Category   : {result['category']}")
        print(f"  Issuer     : {result['issuer']}")
        print(f"  Country    : {result['country']} ({result['country_code']})")
        print(f"  Currency   : {result['currency']}")
    return 0


def run_pay(args):
    from cardit.stripe_pay import charge_card, check_card_live
    try:
        if args.live:
            r = check_card_live(args.card_number, args.expiry, args.cvv, api_key=args.stripe_key)
            if r["live"]:
                print(c("  LIVE    : card is live (charged and refunded $1.00)", "1"))
            else:
                print(c("  DECLINED: " + (r["error"] or "no response"), "1"))
            return 0 if r["live"] else 1
        r = charge_card(
            args.card_number, args.expiry, args.cvv,
            args.amount, currency=args.currency, api_key=args.stripe_key,
        )
        if r["success"]:
            print(c(f"  CHARGED : ${args.amount / 100:.2f} {args.currency} (id={r['id']})", "1"))
        else:
            print(c(f"  DECLINED: {r['error']}", "1"))
        return 0 if r["success"] else 1
    except (ValueError, ImportError) as e:
        print(red(f"Error: {e}"))
        return 1


def main():
    argv = sys.argv[1:]
    subcommand_names = {"check", "generate", "bin", "pay"}
    # Default to "check" so `cardit <number>` and `cardit --file x` keep working,
    # while explicit subcommands (check/generate/bin/pay) dispatch correctly.
    if not argv or argv[0] not in subcommand_names:
        argv.insert(0, "check")

    parser = argparse.ArgumentParser(
        description="Cardit — credit card checker (Luhn, card type, expiry, CVV, BIN, Stripe)"
    )
    subparsers = parser.add_subparsers(dest="command")

    check_p = subparsers.add_parser("check", help="Validate a single card (default)")
    check_p.add_argument("card_number", nargs="?", help="Card number (spaces/hyphens allowed)")
    check_p.add_argument("--expiry", "-e", help="Expiry date MM/YY (e.g. 12/28)")
    check_p.add_argument("--cvv", "-c", help="CVV code (3 or 4 digits)")
    check_p.add_argument("--name", help="Card holder name (display only)")
    check_p.add_argument("--address", help="Card holder address (display only)")
    check_p.add_argument("--json", action="store_true", help="Print machine-readable JSON")
    check_p.add_argument("--file", "-f", help="Read card numbers from a file (one per line)")
    check_p.add_argument("--csv", help="Write bulk results to this CSV file")
    check_p.add_argument("--mask", action="store_true", help="Mask the card number")
    check_p.add_argument("--no-bin", action="store_true", help="Hide BIN details")

    gen_p = subparsers.add_parser("generate", help="Generate Luhn-valid cards by brand")
    gen_p.add_argument("--brand", required=True, help="Card brand (visa, mastercard, amex, ...)")
    gen_p.add_argument("--count", "-n", type=int, default=1, help="Number of cards to generate")
    gen_p.add_argument("--length", type=int, help="Card number length (default: brand default)")
    gen_p.add_argument("--prefix", help="Override the BIN prefix")
    gen_p.add_argument("--full", action="store_true", help="Also generate expiry + CVV")
    gen_p.add_argument("--json", action="store_true", help="Print machine-readable JSON")

    bin_p = subparsers.add_parser("bin", help="Look up BIN details for a prefix")
    bin_p.add_argument("bin", help="BIN (first 6+ digits)")
    bin_p.add_argument("--json", action="store_true", help="Print machine-readable JSON")

    pay_p = subparsers.add_parser("pay", help="Charge a card via Stripe (or $1 live check)")
    pay_p.add_argument("card_number", help="Card number (spaces/hyphens allowed)")
    pay_p.add_argument("--expiry", "-e", required=True, help="Expiry date MM/YY (e.g. 12/28)")
    pay_p.add_argument("--cvv", "-c", required=True, help="CVV code (3 or 4 digits)")
    pay_p.add_argument("--amount", "-a", type=int, default=100, help="Amount in cents (default 100 = $1.00)")
    pay_p.add_argument("--currency", default="usd", help="Currency code (default usd)")
    pay_p.add_argument("--stripe-key", default=None, help="Stripe secret key (or STRIPE_SECRET_KEY)")
    pay_p.add_argument("--live", action="store_true", help="Do a $1 live check instead of a charge")

    args = parser.parse_args(argv)

    if args.command == "generate":
        return run_generate(args)
    if args.command == "bin":
        return run_bin(args)
    if args.command == "pay":
        return run_pay(args)

    # Default: check
    card_number = args.card_number
    expiry = args.expiry
    cvv = args.cvv
    name = args.name
    address = args.address
    want_json = args.json
    want_mask = args.mask
    show_bin = not args.no_bin

    if args.file:
        return run_file(args.file, csv_out=args.csv)
    if not card_number:
        return run_repl()

    r = check_card(card_number, expiry, cvv, name=name, address=address)
    if want_json:
        print(json.dumps(r, indent=2))
    else:
        print_report(r, mask=want_mask, show_bin=show_bin)
    return 0 if r["valid"] else 1


if __name__ == "__main__":
    sys.exit(main())
