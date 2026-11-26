# Cardit — Credit Card Checker

A professional credit card checker (CLI). Validates card numbers using the
Luhn algorithm, detects the card network from the BIN prefix, looks up BIN
details (issuer / country / bank), checks card number length, expiry date,
and CVV, and can generate Luhn-valid cards or charge cards via Stripe.

## Features

- Luhn (mod-10) checksum validation
- Card type detection: Visa, Mastercard, American Express, Discover, RuPay, JCB,
  Diners Club, UnionPay, Elo, Troy
- Card number length validation per card type
- Expiry date validation (MM/YY, must be current month or later) with months-left detail
- CVV validation (3 digits, or 3-4 for Visa)
- **BIN lookup** (issuer / country / bank / card type / currency) from an embedded offline database
- **Test-card detection + risk label**
- **Card generation** — generate Luhn-valid cards by brand (with optional expiry + CVV)
- **Stripe payment** — charge a card or run a $1 live-check (requires `stripe`)
- Masked card number output (`•••• •••• •••• 1111`)
- Interactive REPL mode and bulk file validation (with CSV export)
- Machine-readable `--json` output
- Exit codes: `0` = valid, `1` = invalid, `2` = usage error

## Commands

### check (default) — validate a single card

```bash
python3 cardit/card_checker.py 4111111111111111
python3 cardit/card_checker.py 4111111111111111 --expiry 12/28 --cvv 123
python3 cardit/card_checker.py 4111 1111 1111 1111 -e 12/28 -c 123 --json
python3 cardit/card_checker.py 4111111111111111 --mask --name "John Doe" --address "123 Main St"
```

Spaces and hyphens in the card number are ignored.

### generate — generate Luhn-valid cards by brand

```bash
python3 cardit/card_checker.py generate --brand visa --count 5
python3 cardit/card_checker.py generate --brand mastercard --count 2 --full
python3 cardit/card_checker.py generate --brand amex --count 1 --json
```

### bin — look up BIN details

```bash
python3 cardit/card_checker.py bin 411111
python3 cardit/card_checker.py bin 411111 --json
```

### pay — charge a card via Stripe (or $1 live check)

```bash
python3 cardit/card_checker.py pay 4111111111111111 --expiry 12/28 --cvv 123 --amount 100
python3 cardit/card_checker.py pay 4111111111111111 --expiry 12/28 --cvv 123 --live
```

`--stripe-key` or the `STRIPE_SECRET_KEY` env var is required. `--amount` is in cents.

### Interactive REPL

```bash
python3 cardit/card_checker.py
cardit> 4111111111111111 12/28 123
cardit> q
```

### Bulk from file

One card per line (`<card> [expiry] [cvv]`), `#` starts a comment:

```bash
python3 cardit/card_checker.py --file cards.txt
python3 cardit/card_checker.py --file cards.txt --csv results.csv
```

## Install as a command (optional)

```bash
pip install -e .
cardit 4111111111111111 --expiry 12/28 --cvv 123
```

Install Stripe support:

```bash
pip install -e .[payments]
```

## Tests

```bash
python3 -m unittest cardit.test_card_checker
```

## Known valid test numbers

| Network   | Number             |
|-----------|--------------------|
| Visa      | 4111 1111 1111 1111 |
| Mastercard| 5555 5555 5555 4444 |
| Amex      | 3782 822463 10005  |
| Discover  | 6011 1111 1111 1117 |
| RuPay     | 8210 1999 9999 9997 |
| JCB       | 3530 1111 1111 1116 |
| UnionPay  | 6200 0000 0000 0005 |
| Elo       | 9500 0000 0000 0006 |
| Troy      | 9000 0000 0000 0001 |
