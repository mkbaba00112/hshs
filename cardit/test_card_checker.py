"""Unit tests for Cardit credit card checker."""

import os
import tempfile
import unittest

from cardit.card_checker import (
    check_card,
    check_cvv,
    check_expiry,
    detect_card_type,
    expiry_months_left,
    format_number,
    luhn_check_digit,
    luhn_valid,
    run_file,
)

# Known Luhn-valid test numbers (one per network)
VALID_NUMBERS = [
    "4111111111111111",  # Visa
    "5555555555554444",  # Mastercard
    "378282246310005",   # American Express
    "6011111111111117",  # Discover
    "8210199999999997",  # RuPay
    "3530111111111116",  # JCB
]


class TestLuhn(unittest.TestCase):
    def test_valid_numbers_pass(self):
        for num in VALID_NUMBERS:
            self.assertTrue(luhn_valid(num), f"{num} should be Luhn-valid")

    def test_invalid_numbers_fail(self):
        for num in ("4111111111111112", "1234", "411111111111111"):
            self.assertFalse(luhn_valid(num), f"{num} should be Luhn-invalid")

    def test_check_digit(self):
        # 4111111111111111 is valid, so check digit for the base must be 1
        self.assertEqual(luhn_check_digit("411111111111111"), 1)

    def test_check_digit_round_trip(self):
        # For any valid number, its check digit should round-trip
        for num in VALID_NUMBERS:
            self.assertEqual(luhn_check_digit(num[:-1]), int(num[-1]))


class TestCardTypeDetection(unittest.TestCase):
    def test_known_types(self):
        cases = [
            ("4111111111111111", "Visa"),
            ("5555555555554444", "Mastercard"),
            ("2221000000000000", "Mastercard"),  # MC 2x BIN range
            ("378282246310005", "American Express"),
            ("6011111111111117", "Discover"),
            ("8210199999999997", "RuPay"),
            ("3530111111111116", "JCB"),
            ("3600000000000000", "Diners Club"),
            ("6200000000000000", "UnionPay"),
            ("9500000000000000", "Elo"),
            ("9000000000000000", "Troy"),
        ]
        for number, expected in cases:
            card_type, _ = detect_card_type(number)
            self.assertEqual(card_type, expected, f"{number} -> {card_type}")

    def test_unknown_type(self):
        self.assertEqual(detect_card_type("1234567890123456"), (None, None))


class TestExpiry(unittest.TestCase):
    def test_valid_future_expiry(self):
        ok, _ = check_expiry("12/28")
        self.assertTrue(ok)

    def test_past_expiry(self):
        ok, _ = check_expiry("01/20")
        self.assertFalse(ok)

    def test_invalid_month(self):
        ok, _ = check_expiry("13/28")
        self.assertFalse(ok)

    def test_bad_format(self):
        ok, _ = check_expiry("ab/28")
        self.assertFalse(ok)

    def test_months_left(self):
        months = expiry_months_left("12/28")
        self.assertIsNotNone(months)
        self.assertGreater(months, 0)

    def test_past_expiry_no_months(self):
        self.assertIsNone(expiry_months_left("01/20"))


class TestCVV(unittest.TestCase):
    def test_valid_3_digit(self):
        ok, _ = check_cvv("123", "Visa")
        self.assertTrue(ok)

    def test_visa_4_digit(self):
        ok, _ = check_cvv("1234", "Visa")
        self.assertTrue(ok)

    def test_non_visa_4_digit_invalid(self):
        ok, _ = check_cvv("1234", "Mastercard")
        self.assertFalse(ok)

    def test_non_digit(self):
        ok, _ = check_cvv("12a", "Visa")
        self.assertFalse(ok)


class TestFormatNumber(unittest.TestCase):
    def test_amex_format(self):
        self.assertEqual(
            format_number("378282246310005", "American Express"),
            "3782 822463 10005",
        )

    def test_standard_format(self):
        self.assertEqual(
            format_number("4111111111111111", "Visa"),
            "4111 1111 1111 1111",
        )


class TestCheckCard(unittest.TestCase):
    def test_valid_card_end_to_end(self):
        r = check_card("4111111111111111", "12/28", "123")
        self.assertTrue(r["valid"])
        self.assertEqual(r["card_type"], "Visa")

    def test_invalid_luhn(self):
        r = check_card("4111111111111112")
        self.assertFalse(r["valid"])
        self.assertFalse(r["checks"]["luhn"]["ok"])

    def test_unknown_type_fails(self):
        r = check_card("1234567890123456")
        self.assertFalse(r["valid"])
        self.assertEqual(r["card_type"], None)

    def test_check_digit_hint_present(self):
        r = check_card("4111111111111112")
        self.assertIn("hint", r["checks"]["luhn"])
        self.assertIn("1", r["checks"]["luhn"]["hint"])  # correct digit is 1

    def test_expiry_months_in_result(self):
        r = check_card("4111111111111111", "12/28")
        self.assertIn("months_left", r["checks"]["expiry"])


class TestRunFile(unittest.TestCase):
    def test_bulk_file(self):
        with tempfile.NamedTemporaryFile("w", suffix=".txt", delete=False) as f:
            f.write("# comment\n")
            f.write("\n")
            f.write("4111111111111111\n")
            f.write("5555555555554444\n")
            f.write("4111111111111112\n")
            path = f.name
        try:
            code = run_file(path)
            self.assertEqual(code, 0)
        finally:
            os.unlink(path)


class TestGenerator(unittest.TestCase):
    def test_generate_card_luhn_valid(self):
        from cardit.generator import generate_card
        from cardit.card_checker import luhn_valid
        for brand in ("visa", "mastercard", "amex", "discover", "rupay", "jcb",
                      "diners club", "unionpay", "elo", "troy"):
            num = generate_card(brand)
            self.assertTrue(luhn_valid(num), f"{brand} generated number not Luhn-valid: {num}")

    def test_generate_card_length(self):
        from cardit.generator import generate_card
        from cardit.card_checker import detect_card_type
        num = generate_card("visa")
        self.assertEqual(len(num), 16)
        self.assertEqual(detect_card_type(num)[0], "Visa")

    def test_generate_amex_length(self):
        from cardit.generator import generate_card
        from cardit.card_checker import detect_card_type
        num = generate_card("amex")
        self.assertEqual(len(num), 15)
        self.assertEqual(detect_card_type(num)[0], "American Express")

    def test_generate_cards_count(self):
        from cardit.generator import generate_cards
        cards = generate_cards("visa", count=5)
        self.assertEqual(len(cards), 5)

    def test_generate_full(self):
        from cardit.generator import generate_full
        card = generate_full("visa")
        self.assertIn("number", card)
        self.assertIn("expiry", card)
        self.assertIn("cvv", card)
        self.assertTrue(len(card["number"]) == 16)

    def test_unknown_brand_raises(self):
        from cardit.generator import generate_card
        with self.assertRaises(ValueError):
            generate_card("notabrand")

    def test_is_test_card(self):
        from cardit.generator import is_test_card
        self.assertTrue(is_test_card("4111111111111111"))
        self.assertFalse(is_test_card("4776914967536125"))


class TestBINDb(unittest.TestCase):
    def test_lookup_bin(self):
        from cardit.bin_db import lookup_bin
        result = lookup_bin("411111")
        self.assertIsNotNone(result)
        self.assertEqual(result["brand"], "Visa")
        self.assertEqual(result["country_code"], "US")

    def test_lookup_bin_for_number(self):
        from cardit.bin_db import lookup_bin_for_number
        result = lookup_bin_for_number("4111111111111111")
        self.assertIsNotNone(result)
        self.assertEqual(result["brand"], "Visa")

    def test_lookup_bin_no_match(self):
        from cardit.bin_db import lookup_bin
        self.assertIsNone(lookup_bin("123456"))

    def test_lookup_bin_short(self):
        from cardit.bin_db import lookup_bin_for_number
        self.assertIsNone(lookup_bin_for_number("4111"))


class TestMaskNumber(unittest.TestCase):
    def test_mask_visa(self):
        from cardit.card_checker import mask_number
        self.assertEqual(mask_number("4111111111111111", "Visa"),
                         "•••• •••• •••• 1111")

    def test_mask_amex(self):
        from cardit.card_checker import mask_number
        self.assertEqual(mask_number("378282246310005", "American Express"),
                         "•••• •••••• •••• 0005")

    def test_mask_short(self):
        from cardit.card_checker import mask_number
        self.assertEqual(mask_number("1234"), "•••• 1234")


class TestRisk(unittest.TestCase):
    def test_risk_ok(self):
        from cardit.card_checker import check_card, compute_risk
        r = check_card("4776914967536125")
        self.assertEqual(compute_risk(r), "ok")

    def test_risk_test_card(self):
        from cardit.card_checker import check_card, compute_risk
        r = check_card("4111111111111111")
        self.assertEqual(r["is_test_card"], True)
        self.assertIn("test", r["risk"])

    def test_risk_invalid_checksum(self):
        from cardit.card_checker import check_card, compute_risk
        r = check_card("4111111111111112")
        self.assertEqual(compute_risk(r), "invalid checksum")


class TestCheckCardBin(unittest.TestCase):
    def test_bin_in_result(self):
        r = check_card("4111111111111111")
        self.assertIsNotNone(r["bin"])
        self.assertEqual(r["bin"]["brand"], "Visa")

    def test_name_address_in_result(self):
        r = check_card("4111111111111111", name="John Doe", address="123 Main St")
        self.assertEqual(r["name"], "John Doe")
        self.assertEqual(r["address"], "123 Main St")


class TestDataset(unittest.TestCase):
    def test_all_numbers_luhn_valid(self):
        from cardit.dataset import make_dataset
        from cardit.core import luhn_valid
        for r in make_dataset(count=30, seed=7):
            self.assertTrue(luhn_valid(r["number"]),
                            f"{r['number']} should be Luhn-valid")

    def test_behaviour_cards_first(self):
        from cardit.dataset import make_dataset, BEHAVIOR_CARDS
        recs = make_dataset(count=8, seed=1)
        self.assertEqual([r["number"] for r in recs[:len(BEHAVIOR_CARDS)]],
                         [n for n, _, _ in BEHAVIOR_CARDS])

    def test_required_fields_present(self):
        from cardit.dataset import make_dataset, FIELDS
        for r in make_dataset(count=5, seed=2):
            for f in FIELDS:
                self.assertIn(f, r, f"missing field {f}")
            self.assertTrue(r["name"] and r["street"] and r["city"]
                            and r["email"] and r["phone"] and r["expiry"]
                            and r["cvv"])

    def test_seed_reproducible(self):
        from cardit.dataset import make_dataset
        a = make_dataset(count=10, seed=42)
        b = make_dataset(count=10, seed=42)
        self.assertEqual([r["number"] for r in a], [r["number"] for r in b])
        self.assertEqual([r["name"] for r in a], [r["name"] for r in b])

    def test_expiry_future_and_cvv_rule(self):
        from cardit.dataset import make_dataset
        from cardit.core import check_expiry, check_cvv
        for r in make_dataset(count=12, seed=3):
            ok, _ = check_expiry(r["expiry"])
            self.assertTrue(ok, f"expiry {r['expiry']} should be future")
            ok, _ = check_cvv(r["cvv"], r["brand"])
            self.assertTrue(ok, f"cvv {r['cvv']} invalid for {r['brand']}")

    def test_brands_filter(self):
        from cardit.dataset import make_dataset, BEHAVIOR_CARDS
        recs = make_dataset(count=8, brands=["visa", "mastercard"], seed=5)
        # Behaviour cards are fixed; the brand filter applies to generated ones.
        for r in recs[len(BEHAVIOR_CARDS):]:
            self.assertIn(r["brand"], ("Visa", "Mastercard"))

    def test_unknown_brand_raises(self):
        from cardit.dataset import make_dataset
        with self.assertRaises(ValueError):
            make_dataset(count=2, brands=["diners-plus"], seed=5)

    def test_brand_derived_from_number(self):
        # A given number without an explicit brand must get its real brand,
        # not a random one (BIN DB first, then prefix rules).
        from cardit.dataset import make_record
        cases = [
            ("4242424242424242", "Visa"),              # prefix rule
            ("5555555555554444", "Mastercard"),        # 5x prefix rule
            ("378282246310005", "American Express"),   # 37 prefix rule
            ("4000056655665556", "Visa"),              # BIN DB (400005)
        ]
        for number, expected in cases:
            r = make_record(number=number)
            self.assertEqual(r["brand"], expected, f"{number} -> {r['brand']}")

    def test_render_formats(self):
        from cardit.dataset import make_dataset, render
        recs = make_dataset(count=3, seed=6)
        csv_out = render(recs, "csv")
        self.assertIn("name,number,expiry", csv_out)
        self.assertEqual(len(csv_out.strip().splitlines()), 4)  # header + 3
        json_out = render(recs, "json")
        import json as _json
        self.assertEqual(len(_json.loads(json_out)), 3)
        txt_out = render(recs, "txt")
        self.assertEqual(len(txt_out.strip().splitlines()), 3)


class TestScrapeExtract(unittest.TestCase):
    def test_triples_and_bare_numbers(self):
        from cardit.tor_fetch import extract_card_records
        html = ("<table>"
                "<tr><td>4242 4242 4242 4242</td><td>12/28</td><td>123</td></tr>"
                "<tr><td>5555-5555-5555-4444 | 09/30 | 999</td></tr>"
                "<tr><td>4111111111111111</td></tr>"
                "<tr><td>1234567890123456</td></tr>"  # not Luhn-valid -> dropped
                "</table>")
        recs = extract_card_records(html)
        nums = [r["number"] for r in recs]
        self.assertIn("4242424242424242", nums)
        self.assertIn("5555555555554444", nums)
        self.assertIn("4111111111111111", nums)
        self.assertNotIn("1234567890123456", nums)

    def test_expiry_cvv_captured(self):
        from cardit.tor_fetch import extract_card_records
        recs = extract_card_records("4242424242424242|12/28|123")
        self.assertEqual(recs[0]["expiry"], "12/28")
        self.assertEqual(recs[0]["cvv"], "123")


if __name__ == "__main__":
    unittest.main()
