from sqlmodel import create_engine, SQLModel, Session
from app.core.config import settings

# This import is crucial! It tells SQLModel about your tables
import app.models.models 

# Create the main engine
engine = create_engine(str(settings.MYSQL_DATABASE_URL), echo=True)

def create_db_and_tables():
    """
    Creates all tables in the database based on the models.
    """
    try:
        print("Connecting to database and creating tables...")
        SQLModel.metadata.create_all(engine)
        print("Tables created successfully (if they didn't exist).")
    except Exception as e:
        print(f"Error creating tables: {e}")
        raise

def get_session():
    """
    FastAPI Dependency to get a database session per request.
    """
    with Session(engine) as session:
        yield session

def get_database_url() -> str:
    """
    Get database URL for Alembic migrations.
    """
    return str(settings.MYSQL_DATABASE_URL)
