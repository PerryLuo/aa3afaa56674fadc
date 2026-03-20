import unittest
from unittest.mock import patch
import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

from handlers.math_eval import handle, _extract_expression, _evaluate


class TestExtractExpression(unittest.TestCase):

    def test_colon_with_math_floor(self):
        msg = "Calculate the result, followed by the pound key: Math.floor(472 * 3.14)"
        self.assertEqual(_extract_expression(msg), "Math.floor(472 * 3.14)")

    def test_colon_with_open_paren(self):
        msg = "Transmit the result, followed by the pound key: (Math.floor(100 + 200) % 50)"
        self.assertEqual(_extract_expression(msg), "(Math.floor(100 + 200) % 50)")

    def test_colon_captures_trailing_modulo(self):
        # BUG-008: trailing % N must not be dropped
        msg = "Transmit, followed by the pound key: (Math.floor((546916 * 321316) / (5800 + 1448)) + (7134 % 939)) % 5040"
        expr = _extract_expression(msg)
        self.assertTrue(expr.endswith("% 5040"))

    def test_colon_with_digit_start(self):
        msg = "Compute and transmit: 472 * 3 + 10"
        self.assertEqual(_extract_expression(msg), "472 * 3 + 10")


class TestEvaluate(unittest.TestCase):

    def test_simple_addition(self):
        self.assertEqual(_evaluate("10 + 5"), 15)

    def test_simple_multiplication(self):
        self.assertEqual(_evaluate("6 * 7"), 42)

    def test_modulo(self):
        self.assertEqual(_evaluate("17 % 5"), 2)

    def test_math_floor_converted_to_integer_division(self):
        # Math.floor(10 / 3) == 3
        self.assertEqual(_evaluate("Math.floor(10 / 3)"), 3)

    def test_math_floor_negative(self):
        # Math.floor(-7 / 2) == -4 (floors toward negative infinity)
        self.assertEqual(_evaluate("Math.floor(-7 / 2)"), -4)

    def test_large_integer_precision(self):
        # BUG-009: float division loses precision on large numbers — must use //
        expr = "Math.floor(((4805523 * 6985094) + (3293151 * 5030485) - (8346469 * 9984402)) / 2189101) % 5068"
        self.assertEqual(_evaluate(expr), 1875)

    def test_math_ceil(self):
        # Math.ceil uses float division (// only applied inside Math.floor)
        self.assertEqual(_evaluate("Math.ceil(7 / 2)"), 4)

    def test_math_floor_does_not_affect_ceil(self):
        # // replacement must be scoped to Math.floor only — not break Math.ceil
        self.assertEqual(_evaluate("Math.ceil(7 / 2)"), 4)
        self.assertEqual(_evaluate("Math.floor(7 / 2)"), 3)

    def test_math_round(self):
        self.assertEqual(_evaluate("Math.round(2.5)"), 2)

    def test_math_abs(self):
        self.assertEqual(_evaluate("Math.abs(-42)"), 42)

    def test_math_pow(self):
        self.assertEqual(_evaluate("Math.pow(2, 10)"), 1024)

    def test_nested_expression(self):
        expr = "(Math.floor((619342 * 574010) / (1215 + 1381)) + (90729 % 875)) % 4984"
        result = _evaluate(expr)
        self.assertIsInstance(result, int)
        self.assertGreaterEqual(result, 0)


class TestHandle(unittest.TestCase):

    def test_returns_enter_digits(self):
        msg = "Compute and transmit: 3 + 4"
        result = handle(msg)
        self.assertEqual(result["type"], "enter_digits")

    def test_pound_key_appended(self):
        msg = "Transmit the result, followed by the pound key: 6 * 7"
        result = handle(msg)
        self.assertTrue(result["digits"].endswith("#"))
        self.assertEqual(result["digits"], "42#")

    def test_no_pound_key(self):
        msg = "Compute and transmit: 6 * 7"
        result = handle(msg)
        self.assertEqual(result["digits"], "42")


if __name__ == "__main__":
    unittest.main()
