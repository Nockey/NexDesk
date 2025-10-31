import os
from typing import List

class Settings:
    """
    Holds all application settings. Reads from environment variables
    with default values for local development.
    """

    # --- Database Credentials ---
    # Read from environment variables, with defaults for local dev
    # [FIX] Use the new, dedicated user
    DB_USER: str = os.getenv("DB_USER", "root")
    DB_PASSWORD: str = os.getenv("DB_PASSWORD", "root")
    DB_HOST: str = os.getenv("DB_HOST", "localhost")
    DB_PORT: str = os.getenv("DB_PORT", "3306")
    DB_NAME: str = os.getenv("DB_NAME", "nexdesk")

    # This builds the full connection string
    # We use 'mysql+mysqlconnector' as our driver
    MYSQL_DATABASE_URL: str = (
        f"mysql+mysqlconnector://{DB_USER}:{DB_PASSWORD}@{DB_HOST}:{DB_PORT}/{DB_NAME}"
    )

    # --- Security & JWT Settings ---
    # Secret key for signing JWTs (MUST be kept secret in production)
    # You can generate a good one with: openssl rand -hex 32
    SECRET_KEY: str = os.getenv("SECRET_KEY", "09d25e094faa6ca2556c818166b7a9563b93f7099f6f0f4caa6cf63b88e8d3e7")
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 30  # Access token will be valid for 30 minutes

    # --- API Prefix ---
    API_V1_STR: str = "/api/v1"

    # --- CORS Settings ---
    # A list of origins that are allowed to make requests to our API
    BACKEND_CORS_ORIGINS: List[str] = [
        "http://localhost:5173",  # Default Vite React port
        "http://localhost:3000",  # Default Create React App port
        "http://localhost",
        "http://127.0.0.1",
    ]

     # --- NEW: Sprint 4 Settings ---
    # Gemini API URL (Using v1beta as an example, adjust if needed)
    # NOTE: In a real app, the API key would also be in config/env
    GEMINI_API_URL: str = os.getenv(
        "GEMINI_API_URL",
        "https://generativelanguage.googleapis.com/v1beta/models/gemini-2.5-flash-preview-09-2025:generateContent"
        # Leave key empty for Canvas environment, it injects automatically.
        # If running truly locally outside Canvas, you'd need "?key=YOUR_API_KEY"
    )

    # Notification Webhook URL (Use a service like Webhook.site for testing)
    NOTIFICATION_WEBHOOK_URL: str = os.getenv("NOTIFICATION_WEBHOOK_URL", "YOUR_WEBHOOK_URL_HERE")
    # Example: "https://webhook.site/your-unique-id"

    # Define API Key here if running locally outside Canvas
    GEMINI_API_KEY: str = "AIzaSyDnaDSpfhRUt9N04lzIJZh9TESSs4a7c5E"

# Create a single instance of the Settings class that the rest of the app can import
settings = Settings()

