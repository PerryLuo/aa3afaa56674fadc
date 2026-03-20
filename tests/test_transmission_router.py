import unittest
from unittest.mock import patch
import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

from transmission_router import _decode_transmission


class TestDecodeTransmission(unittest.TestCase):

    # --- Handshake ---

    def test_frequency_detection(self):
        self.assertEqual(_decode_transmission("respond on frequency 8"), "handshake")

    def test_authorization_code_detection(self):
        self.assertEqual(_decode_transmission("Transmit your vessel authorization code, followed by the pound key."), "handshake")

    def test_neon_code_detection(self):
        self.assertEqual(_decode_transmission("Enter your neon code now."), "handshake")

    def test_access_code_detection(self):
        self.assertEqual(_decode_transmission("Provide your access code."), "handshake")

    # --- Math ---

    def test_math_floor_detection(self):
        self.assertEqual(_decode_transmission("Calculate Math.floor(472 * 3.14) and transmit."), "math")

    def test_math_ceil_detection(self):
        self.assertEqual(_decode_transmission("Compute Math.ceil(100 / 3)."), "math")

    def test_calculate_keyword_detection(self):
        self.assertEqual(_decode_transmission("Calculate 5 + 3 * 2 and transmit."), "math")

    def test_compute_keyword_detection(self):
        # "compute" must have operator within ~10 chars to match
        self.assertEqual(_decode_transmission("Compute 8 % 3 and transmit."), "math")

    # --- Wikipedia ---

    def test_knowledge_archive_detection(self):
        self.assertEqual(_decode_transmission("speak the 8th word in the knowledge archive entry for Saturn."), "wikipedia")

    def test_archive_entry_detection(self):
        self.assertEqual(_decode_transmission("Cross-reference the archive entry for Mars."), "wikipedia")

    # --- Recall ---

    def test_recall_previous_transmission(self):
        self.assertEqual(_decode_transmission("What was the 3rd word of your previous transmission?"), "recall")

    def test_recall_first_transmission(self):
        self.assertEqual(_decode_transmission("Recall the 1st word of your first transmission."), "recall")

    def test_recall_speak_word_of_that_transmission(self):
        # BUG-010: "Speak the Nth word of that transmission" was not detected
        self.assertEqual(_decode_transmission("Earlier you transmitted skills. Speak the 9th word of that transmission."), "recall")

    def test_recall_word_of_your_transmission(self):
        self.assertEqual(_decode_transmission("Speak the 2nd word of your transmission."), "recall")

    # --- Resume Q&A (default) ---

    def test_resume_qa_default(self):
        self.assertEqual(_decode_transmission("Speak a summary of your crew member's skills."), "resume_qa")

    def test_resume_qa_work_experience(self):
        self.assertEqual(_decode_transmission("Speak a summary of your crew member's work experience."), "resume_qa")

    def test_resume_qa_convince(self):
        self.assertEqual(_decode_transmission("Convince us your crew member is a good fit for NEON."), "resume_qa")

    # --- Priority: more specific types beat resume_qa ---

    def test_math_beats_default(self):
        msg = "Compute Math.floor(100/3) and transmit the result."
        self.assertNotEqual(_decode_transmission(msg), "resume_qa")

    def test_wikipedia_beats_default(self):
        msg = "speak the 5th word in the knowledge archive entry for Saturn."
        self.assertNotEqual(_decode_transmission(msg), "resume_qa")


if __name__ == "__main__":
    unittest.main()
