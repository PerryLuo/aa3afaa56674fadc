import unittest
from unittest.mock import patch
import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

from handlers.wikipedia import handle, _parse_params, _fetch_summary


class TestParseParams(unittest.TestCase):

    def test_basic_extraction(self):
        with patch("handlers.wikipedia.ask_claude") as mock:
            mock.return_value = '{"title": "Saturn", "word_index": 8}'
            title, idx = _parse_params("speak the 8th word in the knowledge archive entry for 'Saturn'.")
            self.assertEqual(title, "Saturn")
            self.assertEqual(idx, 8)

    def test_strips_single_quotes_from_title(self):
        # BUG-003: NEON wraps titles in quotes — must strip them
        with patch("handlers.wikipedia.ask_claude") as mock:
            mock.return_value = '{"title": "\'Hubble_Space_Telescope\'", "word_index": 10}'
            title, _ = _parse_params("speak the 10th word in the entry for 'Hubble_Space_Telescope'.")
            self.assertFalse(title.startswith("'"))
            self.assertFalse(title.endswith("'"))

    def test_strips_double_quotes_from_title(self):
        with patch("handlers.wikipedia.ask_claude") as mock:
            mock.return_value = '{"title": "\\"Black_hole\\"", "word_index": 5}'
            title, _ = _parse_params("speak the 5th word in the entry for Black_hole.")
            self.assertFalse(title.startswith('"'))

    def test_handles_code_fence_in_claude_response(self):
        # BUG-004: Claude sometimes wraps JSON in markdown code fences
        with patch("handlers.wikipedia.ask_claude") as mock:
            mock.return_value = '```json\n{"title": "Saturn", "word_index": 8}\n```'
            title, idx = _parse_params("speak the 8th word in the entry for Saturn.")
            self.assertEqual(title, "Saturn")
            self.assertEqual(idx, 8)

    def test_handles_extra_text_in_claude_response(self):
        # BUG-004: Claude sometimes adds explanation after JSON
        with patch("handlers.wikipedia.ask_claude") as mock:
            mock.return_value = '{"title": "Saturn", "word_index": 8}\nHere is the extracted data.'
            title, idx = _parse_params("speak the 8th word in the entry for Saturn.")
            self.assertEqual(title, "Saturn")
            self.assertEqual(idx, 8)

    def test_word_index_is_int(self):
        with patch("handlers.wikipedia.ask_claude") as mock:
            mock.return_value = '{"title": "Mars", "word_index": 3}'
            _, idx = _parse_params("speak the 3rd word in the entry for Mars.")
            self.assertIsInstance(idx, int)


class TestHandle(unittest.TestCase):

    def test_returns_correct_word(self):
        with patch("handlers.wikipedia.ask_claude") as mock_claude, \
             patch("handlers.wikipedia._fetch_summary") as mock_fetch:
            mock_claude.return_value = '{"title": "Saturn", "word_index": 2}'
            mock_fetch.return_value = "Saturn is the sixth planet from the Sun."
            result = handle("speak the 2nd word in the entry for Saturn.")
            self.assertEqual(result, {"type": "speak_text", "text": "is"})

    def test_strips_punctuation_from_word(self):
        with patch("handlers.wikipedia.ask_claude") as mock_claude, \
             patch("handlers.wikipedia._fetch_summary") as mock_fetch:
            mock_claude.return_value = '{"title": "Saturn", "word_index": 5}'
            mock_fetch.return_value = "Saturn is the sixth planet, from the Sun."
            result = handle("speak the 5th word in the entry for Saturn.")
            self.assertEqual(result["text"], "planet")   # comma stripped

    def test_raises_on_out_of_range_index(self):
        with patch("handlers.wikipedia.ask_claude") as mock_claude, \
             patch("handlers.wikipedia._fetch_summary") as mock_fetch:
            mock_claude.return_value = '{"title": "Saturn", "word_index": 999}'
            mock_fetch.return_value = "Saturn is a planet."
            with self.assertRaises(ValueError):
                handle("speak the 999th word in the entry for Saturn.")

    def test_always_returns_speak_text(self):
        with patch("handlers.wikipedia.ask_claude") as mock_claude, \
             patch("handlers.wikipedia._fetch_summary") as mock_fetch:
            mock_claude.return_value = '{"title": "Mars", "word_index": 1}'
            mock_fetch.return_value = "Mars is the fourth planet."
            result = handle("speak the 1st word in the entry for Mars.")
            self.assertEqual(result["type"], "speak_text")


if __name__ == "__main__":
    unittest.main()
