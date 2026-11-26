# Cardit — Credit Card Checker

A professional credit card checker (CLI). Validates card numbers using the
Luhn algorithm, detects the card network from the BIN prefix, and checks
card number length, expiry date, and CVV.

## Features

- Luhn (mod-10) checksum validation
- Card type detection: Visa, Mastercard, American Express, Discover, RuPay, JCB, Diners Club
- Card number length validation per card type
- Expiry date validation (MM/YY, must be current month or later)
- CVV validation (3 digits, or 3-4 for Visa)
- Formatted card number output (4-4-4-4, or 4-6-5 for Amex)
- Machine-readable `--json` output
- Exit codes: `0` = valid, `1` = invalid, `2` = usage error

## Usage

```bash
python3 card_checker.py 4111111111111111
python3 card_checker.py 4111111111111111 --expiry 12/28 --cvv 123
python3 card_checker.py 4111 1111 1111 1111 -e 12/28 -c 123 --json
```

Spaces and hyphens in the card number are ignored.

## Known valid test numbers

| Network   | Number             |
|-----------|--------------------|
| Visa      | 4111 1111 1111 1111 |
| Mastercard| 5555 5555 5555 4444 |
| Amex      | 3782 822463 10005  |
| Discover  | 6011 1111 1111 1117 |
| RuPay     | 8210 1999 9999 9997 |
| JCB       | 3530 1111 1111 1116 |
