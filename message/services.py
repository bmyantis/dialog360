
END_CHAT_SIGNAL = "END_CHAT_SIGNAL" 
WELCOME_SIGNAL = "WELCOME_MESSAGE"
UNKNOWN_INPUT = "UNKNOWN_INPUT"

WELCOME_MESSAGE = (
    "Welcome 👋\n\n"
    "Please choose an option:\n"
    "1️⃣ Company Details\n"
    "2️⃣ Product Information\n"
    "3️⃣ End Chat"
)

def get_reply_content(content_id: str) -> str:
    """Returns the user-facing text for a given content ID."""
    if content_id == "COMPANY_DETAILS":
        return "Company Details: Our company was founded in 2020..."
    elif content_id == "PRODUCT_INFO":
        return "Product Information: We offer A, B, and C..."
    elif content_id == UNKNOWN_INPUT:
        return (
            "Sorry, I didn't understand that. Please choose an option:\n"
            "1️⃣ Company Details\n"
            "2️⃣ Product Information\n"
            "3️⃣ End Chat"
        )
    return f"Error: Content ID '{content_id}' not found."


def route_message(text: str) -> str:
    """Routes user input to a definitive signal/content ID."""
    text = text.strip()
    
    if text == "1":
        return "COMPANY_DETAILS"
    elif text == "2":
        return "PRODUCT_INFO"
    elif text == "3":
        return END_CHAT_SIGNAL
    else:
        return UNKNOWN_INPUT