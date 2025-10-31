from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager
from app.core.config import settings
from app.database import create_db_and_tables
from app.api.api_router import api_router

# Asynchronous Context Manager for application lifespan events
# This is the modern way to handle startup and shutdown events in FastAPI
@asynccontextmanager
async def lifespan(app: FastAPI):
    # --- Code to run ON STARTUP ---
    print("Application startup...")
    print("Creating database tables (if they don't exist)...")
    # We call our function from database.py
    create_db_and_tables()
    print("Database tables checked/created.")
    
    yield  # The application runs while the 'yield' is active
    
    # --- Code to run ON SHUTDOWN (if needed) ---
    print("Application shutdown...")

# Create the main FastAPI application instance
app = FastAPI(
    title="NexDesk API",
    description="API for the NexDesk network ticketing system.",
    version="1.0.0",
    lifespan=lifespan  # Pass in our startup/shutdown logic
)

# --- CORS Middleware Setup ---
# This allows our React frontend to communicate with the backend
if settings.BACKEND_CORS_ORIGINS:
    app.add_middleware(
        CORSMiddleware,
        allow_origins=[str(origin) for origin in settings.BACKEND_CORS_ORIGINS],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

# --- Include the Main API Router ---
# This pulls in all our endpoints from /api/api_router.py
# All routes will be prefixed with /api/v1
app.include_router(api_router, prefix=settings.API_V1_STR)

# --- Root Endpoint ---
# A simple "hello world" for the root URL
@app.get("/", tags=["Root"])
def read_root():
    """
    A simple "hello world" endpoint to confirm the API is running.
    """
    return {"message": "Welcome to the NexDesk API!"}

