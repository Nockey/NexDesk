import re
import logging
import uuid
from datetime import datetime, timedelta
from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import OAuth2PasswordRequestForm
from sqlmodel import Session, select

from app.models.models import User, UserRole
from app.models.models import TicketCreate, TicketRead, TicketAssignRequest, TicketStatusUpdateRequest, UserRead, IssueCategoryRead, TicketReopenRequest
from app.models.models import UserCreate, Token
from app.api.dependencies import get_session
from app.core import security
from app.services.security_service import security_service

router = APIRouter()
logger = logging.getLogger(__name__)


@router.post("/register", response_model=UserRead)
def register_new_user(
    *, session: Session = Depends(get_session), user_in: UserCreate
) -> User:
    """
    Create a new user with email verification.
    """
    logger.info(f"Registration attempted for email: {user_in.email}")
    
    # Check if user exists
    statement = select(User).where(User.email == user_in.email)
    existing_user = session.exec(statement).first()
    if existing_user:
        logger.warning(f"Registration failed: Email already exists: {user_in.email}")
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="A user with this email already exists.",
        )

    # Validate password
    password = user_in.password
    if len(password) < 8:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Password must be at least 8 characters long.",
        )
    if not re.search(r"[A-Z]", password):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Password must contain at least one uppercase letter.",
        )
    if not re.search(r"[0-9]", password):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Password must contain at least one number.",
        )
    if not re.search(r"[!@#$%^&*(),.?:{}|<>_]", password):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Password must contain at least one special character.",
        )

    # Hash password
    hashed_password = security.get_password_hash(user_in.password)

    # Create user with verification token
    verification_token = str(uuid.uuid4())
    user = User(
        name=user_in.name,
        email=user_in.email,
        password_hash=hashed_password,
        role=user_in.role,
        contact_number=user_in.contact_number,
        location=user_in.location,
        email_verified=False,
        verification_token=verification_token,
        verification_token_expires=datetime.utcnow() + timedelta(hours=24),
        account_locked=False,
        failed_login_attempts=0
    )

    session.add(user)
    try:
        session.commit()
        session.refresh(user)
        logger.info(f"User registered successfully: {user_in.email}")
    except Exception as e:
        session.rollback()
        logger.error(f"Registration error: {e}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"An error occurred while creating the user: {e}",
        )

    return user


@router.post("/login", response_model=Token)
def login_for_access_token(
    *,
    session: Session = Depends(get_session),
    form_data: OAuth2PasswordRequestForm = Depends(),
) -> Token:
    """
    Standard OAuth2 password flow.
    - Takes username (email) and password from form data.
    - Verifies the user and password.
    - Returns a JWT access token.
    """
    try:
        # 1. Find the user by email (form_data.username is the email)
        statement = select(User).where(User.email == form_data.username)
        user = session.exec(statement).first()

        # 2. Check if user exists and password is correct
        if not user or not security.verify_password(form_data.password, user.password_hash):
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Incorrect email or password",
                headers={"WWW-Authenticate": "Bearer"},
            )

        # 3. Create the access token
        access_token_expires = security.timedelta(
            minutes=security.settings.ACCESS_TOKEN_EXPIRE_MINUTES,
        )
        
        # --- THIS IS THE FIX ---
        # We now add the user's role and name to the token
        # so the frontend can use them.
        token_data = {
            "sub": user.email, 
            "name": user.name,
            "role": user.role.value  # user.role is an Enum, .value gives the string
        }
        # ------------------------

        access_token = security.create_access_token(data=token_data, expires_delta=access_token_expires)

        return Token(access_token=access_token, token_type="bearer")

    except HTTPException:
        raise  # Re-raise validation errors
    except Exception as e:
        # Catch any other unexpected errors
        print(f"Login error: {e}") # Log the full error
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="An unexpected error occurred during login.",
        )

