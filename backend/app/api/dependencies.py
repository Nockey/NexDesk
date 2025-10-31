from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from jose import JWTError, jwt
from pydantic import ValidationError
from sqlmodel import Session, select # Make sure select is imported

from app.core.config import settings
from app.core import security # Needed to verify token
from app.models.models import User
from app.models.schemas import TokenData # Import TokenData
from app.database import get_session # Import the session getter

# This tells FastAPI where to look for the token (in the Authorization header)
# It expects a header like: "Authorization: Bearer <your_token>"
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/api/v1/auth/login")

async def get_current_user(
    session: Session = Depends(get_session), token: str = Depends(oauth2_scheme)
) -> User:
    """
    Dependency function to get the current user from the token.
    Decodes the JWT token, validates it, and fetches the user from the database.
    Raises HTTPException if the token is invalid or the user doesn't exist.
    """
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate credentials",
        headers={"WWW-Authenticate": "Bearer"},
    )
    try:
        payload = jwt.decode(
            token, settings.SECRET_KEY, algorithms=[settings.ALGORITHM]
        )
        # --- FIX: Use 'sub' field from JWT payload ---
        email: str = payload.get("sub")
        if email is None:
            raise credentials_exception
        token_data = TokenData(sub=email, name=payload.get("name"), role=payload.get("role"))

    except (JWTError, ValidationError) as e:
         print(f"Token validation error: {e}") # Debugging
         raise credentials_exception

    # Fetch the user from the database using the email (sub) from the token
    # --- FIX: Query using the 'sub' field from token_data ---
    statement = select(User).where(User.email == token_data.sub)
    user = session.exec(statement).first()

    if user is None:
        raise credentials_exception
    return user

async def get_current_active_user(
    current_user: User = Depends(get_current_user),
) -> User:
    """
    Optional: Add logic here if you need to check if a user is 'active'.
    For now, just returns the user from get_current_user.
    """
    # if not current_user.is_active:
    #     raise HTTPException(status_code=400, detail="Inactive user")
    return current_user

