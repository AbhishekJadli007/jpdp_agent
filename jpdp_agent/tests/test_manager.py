import unittest
from jpdp_agent.manager import handle_case

class TestManager(unittest.TestCase):

    def test_handle_case_valid_complaint(self):
        narrative = (
            "My name is Lee Chong Wei. My IC number is 900101-14-5678, I live at "
            "12, Jalan SS2/24, 47300 Petaling Jaya, Selangor. My email is "
            "leecw90@gmail.com and my phone is 012-345 6789. I want to complain "
            "about an online retailer, XYZ Retail Sdn Bhd. Around 3 May 2026 I "
            "started getting marketing calls from companies I never dealt with. "
            "A friend showed me a contact list being sold on Telegram with my data."
        )
        result = handle_case(narrative)
        self.assertTrue(result["is_complaint"])
        self.assertIsNotNone(result["form"])
        self.assertIsNotNone(result["classification"])

    def test_handle_case_invalid_complaint(self):
        narrative = "This is just a random message with no complaint."
        result = handle_case(narrative)
        self.assertFalse(result["is_complaint"])
        self.assertEqual(result["reason"], "Not a data complaint")
        self.assertEqual(result["explanation"], "The narrative does not contain any identifiable complaint.")

if __name__ == '__main__':
    unittest.main()