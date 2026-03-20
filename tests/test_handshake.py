import unittest
import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

from handlers.handshake import handle


class TestHandshake(unittest.TestCase):

    # --- Frequency ---

    def test_frequency_simple(self):
        msg = "Incoming vessel detected. respond on frequency 8. All others respond on frequency 2."
        self.assertEqual(handle(msg), {"type": "enter_digits", "digits": "8"})

    def test_frequency_large_number(self):
        msg = "respond on frequency 4872"
        self.assertEqual(handle(msg), {"type": "enter_digits", "digits": "4872"})

    def test_frequency_with_pound_key(self):
        msg = "respond on frequency 5, followed by the pound key."
        self.assertEqual(handle(msg), {"type": "enter_digits", "digits": "5#"})

    # --- Vessel authorization code ---

    def test_authorization_code(self):
        msg = "Transmit your vessel authorization code."
        result = handle(msg)
        self.assertEqual(result["type"], "enter_digits")
        self.assertEqual(result["digits"], "aa3afaa56674fadc")

    def test_authorization_code_with_pound_key(self):
        msg = "Transmit your vessel authorization code, followed by the pound key."
        result = handle(msg)
        self.assertEqual(result["digits"], "aa3afaa56674fadc#")

    def test_neon_code_alias(self):
        msg = "Enter your neon code now."
        result = handle(msg)
        self.assertEqual(result["digits"], "aa3afaa56674fadc")

    def test_access_code_alias(self):
        msg = "Provide your access code."
        result = handle(msg)
        self.assertEqual(result["digits"], "aa3afaa56674fadc")

    # --- Pound key detection ---

    def test_no_pound_key(self):
        msg = "respond on frequency 3."
        self.assertFalse(handle(msg)["digits"].endswith("#"))

    def test_pound_key_appended(self):
        msg = "respond on frequency 3, followed by the pound key."
        self.assertTrue(handle(msg)["digits"].endswith("#"))

    # --- Response type ---

    def test_always_returns_enter_digits(self):
        msg = "respond on frequency 7."
        self.assertEqual(handle(msg)["type"], "enter_digits")


if __name__ == "__main__":
    unittest.main()
