from django.test import TestCase

from message.services import (
    END_CHAT_SIGNAL, 
    WELCOME_SIGNAL, 
    UNKNOWN_INPUT,
    WELCOME_MESSAGE,
    get_reply_content,
    route_message
)

class ChatbotRoutingServicesTests(TestCase):

    def setUp(self):
        self.expected_menu_text = (
            "Please choose an option:\n"
            "1️⃣ Company Details\n"
            "2️⃣ Product Information\n"
            "3️⃣ End Chat"
        )
    
    def test_signal_constants_are_unique_and_correct(self):
        """Ensure all signal constants are unique strings."""
        signals = [END_CHAT_SIGNAL, WELCOME_SIGNAL, UNKNOWN_INPUT]
        
        self.assertEqual(len(signals), len(set(signals)), "Signal constants must be unique.")
        
        self.assertEqual(END_CHAT_SIGNAL, "END_CHAT_SIGNAL")
        self.assertEqual(WELCOME_SIGNAL, "WELCOME_MESSAGE")
        self.assertEqual(UNKNOWN_INPUT, "UNKNOWN_INPUT")
        
    def test_welcome_message_constant_content(self):
        """Test the global WELCOME_MESSAGE constant has the expected full text."""
        self.assertIn("Welcome 👋", WELCOME_MESSAGE)
        self.assertIn(self.expected_menu_text, WELCOME_MESSAGE)

    def test_route_message_commands(self):
        """Test routing for valid command inputs (1, 2, 3)."""
        self.assertEqual(route_message("1"), "COMPANY_DETAILS")
        self.assertEqual(route_message(" 1 "), "COMPANY_DETAILS", "Should handle leading/trailing whitespace.")

        self.assertEqual(route_message("2"), "PRODUCT_INFO")

        self.assertEqual(route_message("3"), END_CHAT_SIGNAL)

    def test_route_message_unknown_input(self):
        """Test routing for invalid or empty inputs."""
        self.assertEqual(route_message("gibberish"), UNKNOWN_INPUT)
        self.assertEqual(route_message("4"), UNKNOWN_INPUT)
        self.assertEqual(route_message(""), UNKNOWN_INPUT, "Empty string should return UNKNOWN_INPUT.")
        self.assertEqual(route_message("  \n"), UNKNOWN_INPUT, "Whitespace/newline only should return UNKNOWN_INPUT.")

    def test_get_reply_content_company_details(self):
        """Test fetching the Company Details reply text."""
        reply = get_reply_content("COMPANY_DETAILS")
        self.assertIn("Company Details:", reply)
        self.assertIn("founded in 2020", reply)

    def test_get_reply_content_product_info(self):
        """Test fetching the Product Information reply text."""
        reply = get_reply_content("PRODUCT_INFO")
        self.assertIn("Product Information:", reply)
        self.assertIn("A, B, and C", reply)

    def test_get_reply_content_unknown_input(self):
        """Test fetching the 'Sorry, I didn't understand' menu text."""
        reply = get_reply_content(UNKNOWN_INPUT)
        self.assertIn("Sorry, I didn't understand that.", reply)
        self.assertIn(self.expected_menu_text, reply)

    def test_get_reply_content_invalid_id(self):
        """Test fetching content for an unrecognized content ID."""
        reply = get_reply_content("NON_EXISTENT_ID")
        self.assertIn("Error: Content ID 'NON_EXISTENT_ID' not found.", reply)
