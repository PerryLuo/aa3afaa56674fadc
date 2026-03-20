import unittest
from unittest.mock import patch
import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

from handlers.resume_qa import handle, _parse_length_requirement


class TestParseLengthRequirement(unittest.TestCase):

    # --- between X and Y ---

    def test_between_simple(self):
        self.assertEqual(_parse_length_requirement("respond between 64 and 256 characters"), (64, 256))

    def test_between_with_total(self):
        # BUG-005: "total" between number and "characters" was breaking the regex
        self.assertEqual(_parse_length_requirement("between 64 and 256 total characters"), (64, 256))

    def test_between_case_insensitive(self):
        self.assertEqual(_parse_length_requirement("Between 100 And 200 Characters"), (100, 200))

    # --- exactly N ---

    def test_exactly(self):
        self.assertEqual(_parse_length_requirement("exactly 128 characters"), (128, 128))

    def test_exactly_with_total(self):
        self.assertEqual(_parse_length_requirement("exactly 128 total characters"), (128, 128))

    # --- at least N ---

    def test_at_least(self):
        min_c, max_c = _parse_length_requirement("at least 50 characters")
        self.assertEqual(min_c, 50)
        self.assertEqual(max_c, 256)

    # --- less than / no more than / under / at most ---

    def test_less_than(self):
        # BUG-006: "less than" was missing from the pattern
        self.assertEqual(_parse_length_requirement("in less than 256 total characters"), (1, 256))

    def test_no_more_than(self):
        self.assertEqual(_parse_length_requirement("no more than 200 characters"), (1, 200))

    def test_under(self):
        self.assertEqual(_parse_length_requirement("under 100 characters"), (1, 100))

    def test_at_most(self):
        self.assertEqual(_parse_length_requirement("at most 150 characters"), (1, 150))

    # --- no constraint ---

    def test_no_constraint(self):
        self.assertEqual(_parse_length_requirement("speak about your experience"), (None, None))


class TestHandle(unittest.TestCase):

    RESUME = "Perry is a Senior Software Engineer with experience in AWS and Kubernetes."

    def test_returns_speak_text(self):
        with patch("handlers.resume_qa.ask_claude") as mock:
            mock.return_value = "Perry has strong AWS skills."
            result = handle("Speak about skills, between 10 and 256 total characters.", self.RESUME)
            self.assertEqual(result["type"], "speak_text")

    def test_answer_within_length_returned_directly(self):
        with patch("handlers.resume_qa.ask_claude") as mock:
            mock.return_value = "Perry has strong AWS skills."   # 28 chars — within 10-256
            result = handle("Speak about skills, between 10 and 256 total characters.", self.RESUME)
            self.assertEqual(result["text"], "Perry has strong AWS skills.")

    def test_hard_truncation_when_too_long(self):
        # If Claude keeps returning too-long text, hard truncate at word boundary
        long_answer = "A " * 200   # 400 chars
        with patch("handlers.resume_qa.ask_claude") as mock:
            mock.return_value = long_answer.strip()
            result = handle("Speak about skills, between 10 and 256 total characters.", self.RESUME)
            self.assertLessEqual(len(result["text"]), 256)

    def test_no_length_constraint_returns_as_is(self):
        with patch("handlers.resume_qa.ask_claude") as mock:
            mock.return_value = "Perry is a great engineer."
            result = handle("Tell me about Perry.", self.RESUME)
            self.assertEqual(result["text"], "Perry is a great engineer.")

    def test_retry_called_when_first_response_too_long(self):
        short = "Perry builds scalable systems."         # 30 chars — within 10-50
        long  = "Perry is a very experienced engineer who has worked on many complex distributed systems projects." # >50
        with patch("handlers.resume_qa.ask_claude") as mock:
            mock.side_effect = [long, short]   # first call too long, retry succeeds
            result = handle("Speak about skills, between 10 and 50 characters.", self.RESUME)
            self.assertEqual(mock.call_count, 2)
            self.assertEqual(result["text"], short)


if __name__ == "__main__":
    unittest.main()
