import logging
import httpx
import json
from sqlmodel import Session, select
from tenacity import retry, stop_after_attempt, wait_exponential, RetryError

from app.models.models import Ticket, IssueCategory, TicketSeverity

from app.core.config import settings # Import settings

logger = logging.getLogger(__name__)

# Define the expected JSON schema for Gemini's response
GEMINI_JSON_SCHEMA = {
    "type": "OBJECT",
    "properties": {
        "suggested_severity": {
            "type": "STRING",
            "description": "Suggested severity: low, medium, or high.",
            "enum": [TicketSeverity.low.value, TicketSeverity.medium.value, TicketSeverity.high.value] # Use enum values
        },
        "suggested_category_name": {
            "type": "STRING",
            "description": "Suggested category name from the provided list.",
            # Enum will be added dynamically based on DB categories
        },
         "confidence_score": {
             "type": "NUMBER",
             "description": "Confidence score between 0.0 and 1.0 for the overall classification."
         },
         "suggestion_reason": {
              "type": "STRING",
              "description": "Brief (1 sentence) reason for the classification based on the description."
         }
    },
    "required": ["suggested_severity", "suggested_category_name", "suggestion_reason", "confidence_score"]
}

# Retry decorator: waits exponentially, stops after 3 attempts on specific exceptions
@retry(
    wait=wait_exponential(multiplier=1, min=1, max=5),
    stop=stop_after_attempt(3),
    retry_error_callback=lambda retry_state: None # Return None if all retries fail
)
async def _call_gemini_api_with_retry(payload: dict) -> dict | None:
    """Helper function to make the async API call with retry logic."""
    # If running locally OUTSIDE Canvas and need API key:
    api_key = settings.GEMINI_API_KEY
    api_url = f"{settings.GEMINI_API_URL}?key={api_key}" if api_key else settings.GEMINI_API_URL
    #api_url = settings.GEMINI_API_URL # Assumes key is in URL or handled by Canvas

    async with httpx.AsyncClient() as client:
        try:
            logger.info(f"Calling Gemini API at {api_url}")
            # logger.debug(f"Gemini Payload: {json.dumps(payload, indent=2)}") # Debugging payload
            response = await client.post(
                api_url,
                headers={'Content-Type': 'application/json'},
                json=payload,
                timeout=30.0 # Increased timeout for generative models
            )
            response.raise_for_status() # Raise exception for 4xx/5xx errors

            result = response.json()
            # logger.debug(f"Gemini Raw Response: {json.dumps(result, indent=2)}") # Debugging response

            # Safely extract text containing the JSON response from candidates
            candidate = result.get("candidates", [{}])[0] if result.get("candidates") else {}
            content_part = candidate.get("content", {}).get("parts", [{}])[0] if candidate.get("content") else {}
            json_text = content_part.get("text")

            if json_text:
                logger.info("Successfully received JSON text from Gemini.")
                # logger.debug(f"Gemini JSON Text: {json_text}")
                # Attempt to parse the JSON string
                try:
                    parsed_json = json.loads(json_text)
                    logger.info("Successfully parsed JSON response from Gemini.")
                    return parsed_json
                except json.JSONDecodeError as json_exc:
                    logger.error(f"Error decoding JSON response from Gemini: {json_exc}. Response text: {json_text}")
                    return None # Failed to parse valid JSON
            else:
                logger.warning("Gemini response did not contain expected text part.")
                # Log the full response if text is missing for debugging
                logger.debug(f"Gemini response missing text: {json.dumps(result, indent=2)}")
                return None

        except httpx.TimeoutException:
            logger.warning("Gemini API call timed out. Retrying...")
            raise # Reraise to trigger tenacity retry
        except httpx.RequestError as exc:
            # Errors related to connection, DNS, etc. Often worth retrying.
            logger.error(f"HTTP Request error calling Gemini API: {exc}. Retrying...")
            raise # Reraise to trigger tenacity retry
        except httpx.HTTPStatusError as exc:
            logger.error(f"HTTP Status error calling Gemini API: {exc.response.status_code} - {exc.response.text}")
            # Only retry server errors (5xx)
            if 500 <= exc.response.status_code < 600:
                logger.warning("Gemini returned server error. Retrying...")
                raise # Reraise server errors to trigger retry
            else:
                 # Client errors (4xx) usually mean bad request, don't retry
                 logger.error(f"Gemini returned client error {exc.response.status_code}. Not retrying.")
                 return None
        except Exception as exc:
             # Catch unexpected errors during the API call process
             logger.error(f"An unexpected error occurred calling Gemini: {exc}", exc_info=True)
             # Do not retry unexpected errors by default
             return None

async def get_ai_classification(session: Session, ticket: Ticket) -> dict:
    """
    Calls the Gemini API asynchronously to classify a ticket based on its description.
    Returns a dictionary with suggested severity, category_name, etc., or defaults.
    """
    logger.info(f"--- REAL AI SERVICE CALLED for Ticket ID: {ticket.ticket_id} ---")

    # 1. Get available category names from DB for the prompt
    try:
        category_statement = select(IssueCategory.category_name)
        results = session.exec(category_statement).all()
        available_categories = results if results else ["General Issue", "Connectivity", "Slow Speed"] # Fallback categories
        logger.info(f"Available categories for AI prompt: {available_categories}")
    except Exception as db_exc:
        logger.error(f"Failed to fetch categories from DB for AI prompt: {db_exc}", exc_info=True)
        available_categories = ["General Issue", "Connectivity", "Slow Speed"] # Use fallback

    # 2. Construct the prompt for Gemini
    prompt = f"""
    Analyze the following IT support ticket description and classify it.
    Description: "{ticket.issue_description}"

    Available Categories: {', '.join(available_categories)}
    Available Severities: low, medium, high

    Based *only* on the description and the available options, suggest the most appropriate severity and category.
    Provide a confidence score (0.0 to 1.0) and a brief (1 sentence) reason for your classification.
    Format your response STRICTLY as a JSON object matching the provided schema.
    """

    # 3. Prepare the payload for Gemini API with JSON schema enforcement
    schema_with_dynamic_enum = GEMINI_JSON_SCHEMA.copy()
    schema_with_dynamic_enum["properties"]["suggested_category_name"]["enum"] = available_categories

    payload = {
        "contents": [{"parts": [{"text": prompt}]}],
        "generationConfig": {
            "responseMimeType": "application/json",
            "responseSchema": schema_with_dynamic_enum,
        },
        # Optional: Add safety settings if needed
        # "safetySettings": [ ... ]
    }

    # 4. Call the API (async with retry)
    ai_result_json: dict | None = None
    try:
        ai_result_json = await _call_gemini_api_with_retry(payload)
    except RetryError:
         logger.error("Gemini API call failed after multiple retries.")
         ai_result_json = None # Ensure it's None if all retries failed

    # 5. Process the result or return defaults
    if ai_result_json and isinstance(ai_result_json, dict):
        logger.info(f"AI classification successful for ticket {ticket.ticket_id}")
        # Validate required fields are present, though schema should enforce this
        processed_result = {
            "suggested_severity": ai_result_json.get("suggested_severity"),
            # Find the category ID matching the returned name
            "suggested_category_id": None, # Default to None
            "suggestion_reason": ai_result_json.get("suggestion_reason", "AI suggestion."),
            "confidence_score": ai_result_json.get("confidence_score"),
            "prompt_used": prompt, # Log the prompt for debugging
        }
        # Attempt to map suggested category name back to ID
        suggested_name = ai_result_json.get("suggested_category_name")
        if suggested_name:
             cat_id_statement = select(IssueCategory.category_id).where(IssueCategory.category_name == suggested_name)
             cat_id_result = session.exec(cat_id_statement).first()
             if cat_id_result:
                 processed_result["suggested_category_id"] = cat_id_result
                 logger.info(f"Mapped AI category '{suggested_name}' to ID: {cat_id_result}")
             else:
                 logger.warning(f"AI suggested category '{suggested_name}' not found in database.")

        logger.info(f"--- REAL AI SERVICE ENDED --- Returning: {processed_result}")
        return processed_result
    else:
        logger.warning(f"AI classification failed or returned invalid data for ticket {ticket.ticket_id}. Returning defaults.")
        # Return default values if AI fails
        default_result = {
            "suggested_severity": None,
            "suggested_category_id": None,
            "suggestion_reason": "AI classification failed or unavailable.",
            "confidence_score": 0.0,
            "prompt_used": prompt,
        }
        logger.info(f"--- REAL AI SERVICE ENDED --- Returning defaults: {default_result}")
        return default_result

# Potential future AI function
# async def get_ai_resolution_suggestion(session: Session, ticket: Ticket) -> str:
#    logger.info(f"--- REAL AI RESOLUTION SUGGESTION for Ticket ID: {ticket.ticket_id} ---")
#    # 1. Fetch relevant history/similar tickets (RAG - advanced)
#    # 2. Construct prompt
#    # 3. Call Gemini API (text generation, not JSON schema)
#    # 4. Return suggested step(s) as a string
#    return "Mock suggestion: Check the customer's modem connection."

