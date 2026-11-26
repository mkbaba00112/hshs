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


if __name__ == "__main__":
    unittest.main()
