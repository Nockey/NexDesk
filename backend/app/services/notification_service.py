import logging

logger = logging.getLogger(__name__)

# Mock function - Just logs the notification
def send_notification(to: str, message: str):
    """
    (MOCK) Simulates sending a notification (e.g., email, SMS).
    Currently just prints to the console/log.
    """
    logger.info(f"--- MOCK NOTIFICATION SERVICE CALLED ---")
    logger.info(f"Recipient: {to}")
    logger.info(f"Message: {message}")
    logger.info(f"--- MOCK NOTIFICATION SERVICE ENDED ---")
    # In a real service, this would involve API calls (e.g., to Twilio, SendGrid, or a webhook)
    # We will implement the real version (e.g., webhook) in Sprint 4.

    # No return value needed for the mock

