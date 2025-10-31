import re
from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import OAuth2PasswordRequestForm
from sqlmodel import Session, select
from typing import Any

from app.models.models import User, UserRole
from app.models.schemas import UserCreate, UserRead, Token
from app.api.dependencies import get_session
from app.core import security

router = APIRouter()


@router.post("/register", response_model=UserRead)
def register_new_user(
    *, session: Session = Depends(get_session), user_in: UserCreate
) -> User:
    """
    Create a new user.
    - Validates email and password.
    - Hashes the password.
    - Saves to the database.
    """
    # Check if user with this email already exists
    statement = select(User).where(User.email == user_in.email)
    existing_user = session.exec(statement).first()
    if existing_user:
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

    # Hash the password
    hashed_password = security.get_password_hash(user_in.password)

    # Create user object
    # We use .from_orm() to create the User model from the UserCreate schema
    user = User.from_orm(user_in, update={"password_hash": hashed_password})

    # Add to session, commit, and refresh
    session.add(user)
    try:
        session.commit()
        session.refresh(user)
    except Exception as e:
        session.rollback()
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

