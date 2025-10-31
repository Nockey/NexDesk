from sqlmodel import create_engine, SQLModel, Session
from app.core.config import settings

# This import is crucial! It tells SQLModel about your tables
# when create_db_and_tables() is called.
import app.models.models  

# Create the main engine
# We set echo=True for debugging, it will print all SQL commands
# We read the full URL directly from the settings object
engine = create_engine(str(settings.MYSQL_DATABASE_URL), echo=True)


def create_db_and_tables():
    """
    Creates all tables in the database based on the models.
    This function is called by the seeder or the main app startup.
    """
    try:
        print("Connecting to database and creating tables...")
        # The 'import app.models.models' above ensures that SQLModel's
        # metadata knows about all your table models before this line runs.
        SQLModel.metadata.create_all(engine)
        print("Tables created successfully (if they didn't exist).")
    except Exception as e:
        print(f"Error creating tables: {e}")
        raise

def get_session():
    """
    FastAPI Dependency to get a database session per request.
    We will use this in Sprint 1.
    """
    with Session(engine) as session:
        yield session

