"""Synthetic cardholder dataset for Cardit.

Generates realistic *test* card records — cardholder name, card number
(Luhn-valid), expiry, CVV, billing address, email, phone — for testing the
checker, bulk validation, and payment flows. All data is synthetic (no real
cardholder data); every generated number is Luhn-valid and detected as the
requested brand by ``detect_card_type``.

Records mix two sources:
  * fixed behaviour cards (well-known Stripe test numbers with known
    payment behaviour — frictionless, 3DS, decline)
  * freshly generated Luhn-valid numbers across every supported brand

Output helpers render the dataset as CSV, JSON, or plain text
(``number expiry cvv`` per line — consumable by ``cardit check --file``
and ``cardit pay --file``).
"""

import csv
import io
import json
import random

from cardit.bin_db import lookup_bin_for_number
from cardit.generator import GENERATION_SPECS, generate_card

# --------------------------------------------------------------------------
# Synthetic name / address pools (mixed countries)
# --------------------------------------------------------------------------

FIRST_NAMES = [
    "Aarav", "Priya", "Rohit", "Ananya", "Vikram", "Meera", "Arjun", "Kavya",
    "Rajesh", "Sneha", "John", "Emily", "Michael", "Sarah", "David", "Emma",
    "James", "Olivia", "Daniel", "Sophia", "Hassan", "Fatima", "Wei", "Ling",
    "Carlos", "Sofia", "Ahmed", "Aisha", "Marco", "Elena",
]

LAST_NAMES = [
    "Sharma", "Patel", "Iyer", "Reddy", "Singh", "Mehta", "Kapoor", "Fernandes",
    "Smith", "Johnson", "Brown", "Davis", "Miller", "Wilson", "Moore", "Taylor",
    "Anderson", "Thomas", "Jackson", "Garcia", "Khan", "Chen", "Wang", "Kim",
    "Silva", "Costa", "Rossi", "Muller", "Vanderberg", "OBrien",
]

STREETS = [
    "MG Road", "Brigade Road", "Park Street", "Maple Avenue", "Oak Street",
    "Main Street", "High Street", "Church Lane", "Station Road", "Market Road",
    "Elm Drive", "Cedar Lane", "Palm Grove", "Rose Street", "Lake View Road",
]

# country_code -> (city, state, zip) pool
CITY_POOLS = {
    "US": [("New York", "NY", "10001"), ("Los Angeles", "CA", "90001"),
           ("Chicago", "IL", "60601"), ("Houston", "TX", "77001"),
           ("Seattle", "WA", "98101")],
    "IN": [("Mumbai", "Maharashtra", "400001"), ("Delhi", "DL", "110001"),
           ("Bengaluru", "Karnataka", "560001"), ("Chennai", "TN", "600001"),
           ("Hyderabad", "TS", "500001")],
    "GB": [("London", "England", "EC1A 1AA"), ("Manchester", "England", "M1 1AE"),
           ("Birmingham", "England", "B1 1BB")],
    "CA": [("Toronto", "ON", "M5H 2N2"), ("Vancouver", "BC", "V6B 1A1")],
    "AU": [("Sydney", "NSW", "2000"), ("Melbourne", "VIC", "3000")],
    "DE": [("Berlin", "Berlin", "10115"), ("Munich", "Bavaria", "80331")],
}

CURRENCY_BY_COUNTRY = {
    "US": "USD", "IN": "INR", "GB": "GBP", "CA": "CAD", "AU": "AUD", "DE": "EUR",
}

# brand canonical key -> display name (fallback when BIN lookup misses)
BRAND_DISPLAY = {
    "visa": "Visa", "mastercard": "Mastercard", "american express": "American Express",
    "discover": "Discover", "rupay": "RuPay", "jcb": "JCB",
    "diners club": "Diners Club", "unionpay": "UnionPay", "elo": "Elo", "troy": "Troy",
}

# Fixed behaviour cards: (number, brand, note). Numbers are well-known test
# cards with deterministic Stripe test-mode behaviour.
BEHAVIOR_CARDS = [
    ("4242424242424242", "visa", "Stripe: frictionless success"),
    ("4000002760003184", "visa", "Stripe: always triggers 3DS"),
    ("4000000000009995", "visa", "Stripe: insufficient-funds decline"),
    ("5555555555554444", "mastercard", "Mastercard: frictionless success"),
    ("378282246310005", "american express", "Amex: test card"),
    ("6200000000000005", "unionpay", "UnionPay: test card"),
]

FIELDS = [
    "name", "number", "expiry", "cvv", "brand", "bin", "issuer", "card_type",
    "category", "country", "country_code", "currency", "street", "city",
    "state", "zip", "email", "phone", "note",
]


def _pick(rng, seq):
    return seq[rng.randrange(len(seq))]


def _digits(rng, n):
    return "".join(rng.choice("0123456789") for _ in range(n))


def _expiry(rng):
    """Future MM/YY expiry (2027-2033)."""
    year = rng.randint(2027, 2033)
    month = rng.randint(1, 12)
    return f"{month:02d}/{year % 100:02d}"


def _cvv(rng, brand):
    """CVV matching Cardit's check_cvv rule (3 digits; 3-4 for Visa)."""
    if brand == "visa":
        return _digits(rng, rng.randint(3, 4))
    return _digits(rng, 3)


def _email(rng, first, last):
    base = (first + "." + last).lower()
    base = "".join(ch for ch in base if ch.isalpha())
    return f"{base}{rng.randint(1, 99)}@example.com"


def _phone(rng, country_code):
    if country_code in ("US", "CA"):
        return f"+1-{_digits(rng, 3)}-{_digits(rng, 3)}-{_digits(rng, 4)}"
    if country_code == "IN":
        return f"+91-{_digits(rng, 10)}"
    if country_code == "GB":
        return f"+44{_digits(rng, 10)}"
    return f"+{country_code}{_digits(rng, 9)}"


def enrich(record, rng=None):
    """Fill in brand / BIN / address fields for a record with at least a
    ``number``. Shared by the dataset generator and the Tor scraper."""
    rng = rng or random
    number = "".join(ch for ch in record.get("number", "") if ch.isdigit())
    record["number"] = number
    bin_info = lookup_bin_for_number(number)
    if bin_info:
        record.setdefault("brand", bin_info["brand"])
        record.setdefault("bin", bin_info["bin"])
        record.setdefault("issuer", bin_info["issuer"])
        record.setdefault("card_type", bin_info["card_type"])
        record.setdefault("category", bin_info["category"])
        record.setdefault("country", bin_info["country"])
        record.setdefault("country_code", bin_info["country_code"])
        record.setdefault("currency", bin_info["currency"])
    else:
        brand = record.get("brand") or "Visa"
        record.setdefault("bin", number[:6])
        record.setdefault("brand", brand)
        record.setdefault("issuer", f"{brand} Issuer (synthetic)")
        record.setdefault("card_type", _pick(rng, ["Credit", "Debit"]))
        record.setdefault("category", _pick(rng, ["Classic", "Gold", "Platinum"]))
        cc = _pick(rng, list(CURRENCY_BY_COUNTRY))
        record.setdefault("country_code", cc)
        record.setdefault("country", {"US": "United States", "IN": "India",
                                      "GB": "United Kingdom", "CA": "Canada",
                                      "AU": "Australia", "DE": "Germany"}[cc])
        record.setdefault("currency", CURRENCY_BY_COUNTRY[cc])

    # Address block
    if not record.get("street"):
        cc = record.get("country_code", "US")
        city, state, zc = _pick(rng, CITY_POOLS.get(cc, CITY_POOLS["US"]))
        record.setdefault("street", f"{rng.randint(1, 999)} {_pick(rng, STREETS)}")
        record.setdefault("city", city)
        record.setdefault("state", state)
        record.setdefault("zip", zc)
    if not record.get("name"):
        record["name"] = f"{_pick(rng, FIRST_NAMES)} {_pick(rng, LAST_NAMES)}"
    if not record.get("email"):
        first, _, last = record["name"].partition(" ")
        record["email"] = _email(rng, first, last)
    if not record.get("phone"):
        record["phone"] = _phone(rng, record.get("country_code", "US"))
    if not record.get("expiry"):
        record["expiry"] = _expiry(rng)
    brand_key = (record.get("brand") or "visa").lower()
    if not record.get("cvv"):
        record["cvv"] = _cvv(rng, brand_key)
    record.setdefault("note", "")
    return record


def _derive_brand_key(number):
    """Best-effort brand key from a card number: BIN DB first, then prefix
    rules (``detect_card_type``). Returns ``None`` if undecidable."""
    digits = "".join(ch for ch in str(number) if ch.isdigit())
    if len(digits) < 13:
        return None
    from cardit.generator import ALIAS_MAP

    def _key(display_name):
        key = display_name.lower()
        return ALIAS_MAP.get(key, key)

    info = lookup_bin_for_number(digits)
    if info:
        key = _key(info["brand"])
        if key in GENERATION_SPECS:
            return key
    from cardit.core import detect_card_type
    card_type, _ = detect_card_type(digits)
    if card_type:
        key = _key(card_type)
        if key in GENERATION_SPECS:
            return key
    return None


def make_record(brand=None, rng=None, number=None, note=None):
    """Generate one synthetic cardholder record.

    ``brand``: any supported brand (aliases accepted). ``number``: override
    the card number (still BIN-enriched). ``note``: free-text annotation.

    When ``number`` is given without ``brand``, the brand is derived from
    the number (BIN DB, then prefix rules) instead of chosen at random.
    """
    rng = rng or random
    if brand:
        key = brand.strip().lower().replace("-", " ")
        from cardit.generator import ALIAS_MAP
        key = ALIAS_MAP.get(key, key)
        if key not in GENERATION_SPECS:
            raise ValueError(f"Unknown brand: {brand!r}")
    else:
        key = _derive_brand_key(number) if number is not None else None
        if key is None:
            key = _pick(rng, list(GENERATION_SPECS))
    if number is None:
        number = generate_card(key, rng=rng)
    record = {
        "name": "", "number": number, "expiry": "", "cvv": "",
        "brand": BRAND_DISPLAY.get(key, key.title()),
        "note": note or "",
    }
    return enrich(record, rng)


def make_dataset(count=25, brands=None, seed=None):
    """Generate a dataset of ``count`` synthetic cardholder records.

    The first records use the fixed behaviour cards (known payment
    behaviour), the rest are freshly generated across ``brands`` (default:
    every supported brand). ``seed`` makes the output reproducible.
    """
    rng = random.Random(seed)
    if brands:
        from cardit.generator import ALIAS_MAP
        keys = []
        for b in brands:
            key = b.strip().lower().replace("-", " ")
            key = ALIAS_MAP.get(key, key)
            if key not in GENERATION_SPECS:
                raise ValueError(f"Unknown brand: {b!r}")
            keys.append(key)
    else:
        keys = list(GENERATION_SPECS)

    records = []
    for i in range(count):
        if i < len(BEHAVIOR_CARDS):
            num, brand, note = BEHAVIOR_CARDS[i]
        else:
            num, brand, note = None, _pick(rng, keys), ""
        records.append(make_record(brand=brand, rng=rng, number=num, note=note))
    return records


def dataset_to_csv(records):
    buf = io.StringIO()
    writer = csv.DictWriter(buf, fieldnames=FIELDS, lineterminator="\n")
    writer.writeheader()
    for r in records:
        writer.writerow({k: r.get(k, "") for k in FIELDS})
    return buf.getvalue()


def dataset_to_json(records):
    return json.dumps(records, indent=2)


def dataset_to_txt(records):
    """One ``number expiry cvv`` per line — consumable by check/pay --file."""
    return "".join(f"{r['number']} {r['expiry']} {r['cvv']}\n" for r in records)


def render(records, fmt="csv"):
    if fmt == "csv":
        return dataset_to_csv(records)
    if fmt == "json":
        return dataset_to_json(records)
    if fmt == "txt":
        return dataset_to_txt(records)
    raise ValueError(f"Unknown format: {fmt!r} (use csv, json, or txt)")
