import unittest
from unittest.mock import patch
import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

from handlers.recall import handle, _extract_word_position, _find_target_response


HISTORY = [
    {"question": "Speak a summary of your crew member's best project...",    "text": "Led microservices migration for five critical apps using Docker and Kubernetes."},
    {"question": "Speak a summary of your crew member's education...",       "text": "Bachelor of Arts in Economics from UC Davis."},
    {"question": "Speak a summary of your crew member's skills...",          "text": "Perry is skilled in AWS Kubernetes and distributed systems."},
    {"question": "Speak a summary of your crew member's work experience...", "text": "Senior Software Engineer at RVO Health leading migrations."},
]


class TestExtractWordPosition(unittest.TestCase):

    def test_ordinal_2nd(self):
        self.assertEqual(_extract_word_position("Speak the 2nd word of that transmission."), 2)

    def test_ordinal_1st(self):
        self.assertEqual(_extract_word_position("What was the 1st word?"), 1)

    def test_ordinal_10th(self):
        self.assertEqual(_extract_word_position("Speak the 10th word."), 10)

    def test_no_ordinal_suffix(self):
        self.assertEqual(_extract_word_position("Speak the 3 word of the transmission."), 3)

    def test_raises_if_no_number(self):
        with self.assertRaises(ValueError):
            _extract_word_position("Speak a word from somewhere.")


class TestFindTargetResponse(unittest.TestCase):

    def test_previous(self):
        msg = "What was the 2nd word of your previous transmission?"
        self.assertEqual(_find_target_response(msg, HISTORY), HISTORY[-1]["text"])

    def test_last(self):
        msg = "Speak the 1st word of your last transmission."
        self.assertEqual(_find_target_response(msg, HISTORY), HISTORY[-1]["text"])

    def test_first(self):
        msg = "What was the 3rd word of your first transmission?"
        self.assertEqual(_find_target_response(msg, HISTORY), HISTORY[0]["text"])

    def test_second(self):
        msg = "What was the 2nd word of your second transmission?"
        self.assertEqual(_find_target_response(msg, HISTORY), HISTORY[1]["text"])

    def test_nth_numeric(self):
        msg = "Speak the 1st word of your 3rd transmission."
        self.assertEqual(_find_target_response(msg, HISTORY), HISTORY[2]["text"])

    def test_topic_based_uses_claude(self):
        # BUG-011: topic reference like "your skills transmission" must use Claude
        msg = "Earlier you transmitted your crew member's skills. Speak the 2nd word of that transmission."
        with patch("handlers.recall.ask_claude") as mock:
            mock.return_value = "3"   # Claude says index 3 = skills response
            result = _find_target_response(msg, HISTORY)
            self.assertEqual(result, HISTORY[2]["text"])
            mock.assert_called_once()


class TestHandle(unittest.TestCase):

    def test_returns_correct_word_position_based(self):
        msg = "What was the 2nd word of your previous transmission?"
        # HISTORY[-1]["text"] = "Senior Software Engineer at RVO Health leading migrations."
        # word 2 = "Software"
        result = handle(msg, HISTORY)
        self.assertEqual(result, {"type": "speak_text", "text": "Software"})

    def test_returns_correct_word_first(self):
        msg = "What was the 1st word of your first transmission?"
        # HISTORY[0]["text"] = "Led microservices migration..."
        # word 1 = "Led"
        result = handle(msg, HISTORY)
        self.assertEqual(result, {"type": "speak_text", "text": "Led"})

    def test_topic_based_returns_correct_word(self):
        msg = "Earlier you transmitted your crew member's education. Speak the 4th word of that transmission."
        # HISTORY[1]["text"] = "Bachelor of Arts in Economics from UC Davis."
        # word 4 = "in"
        with patch("handlers.recall.ask_claude") as mock:
            mock.return_value = "2"   # Claude matches index 2 = education
            result = handle(msg, HISTORY)
            self.assertEqual(result["text"], "in")

    def test_raises_on_empty_history(self):
        with self.assertRaises(ValueError):
            handle("Speak the 1st word of your previous transmission.", [])

    def test_raises_on_out_of_range_word_position(self):
        msg = "What was the 99th word of your first transmission?"
        with self.assertRaises(ValueError):
            handle(msg, HISTORY)

    def test_always_returns_speak_text(self):
        msg = "What was the 1st word of your previous transmission?"
        result = handle(msg, HISTORY)
        self.assertEqual(result["type"], "speak_text")


if __name__ == "__main__":
    unittest.main()
