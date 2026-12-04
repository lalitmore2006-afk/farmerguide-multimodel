"""
AgriMind AI — Authentication Router
Handles user registration, login, profile retrieval and updates.
"""

from fastapi import APIRouter, Depends, HTTPException, Request, status
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import User
from app.schemas import (
    UserRegister, UserLogin, Token, UserResponse, UserUpdate
)
from app.utils.auth import (
    burn_password_check, hash_password, verify_password, create_access_token, get_current_user
)
from app.utils.rate_limit import client_ip, enforce, login_ip_limiter, login_limiter, register_limiter

TOO_MANY_ATTEMPTS = "Too many attempts. Please wait a few minutes and try again."

router = APIRouter(prefix="/auth", tags=["Authentication"])


@router.post("/register", response_model=Token, status_code=status.HTTP_201_CREATED)
def register(data: UserRegister, request: Request, db: Session = Depends(get_db)):
    """Register a new user account."""
    enforce(register_limiter, client_ip(request), TOO_MANY_ATTEMPTS)
    # Check if email already exists
    existing = db.query(User).filter(User.email == data.email).first()
    if existing:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="An account with this email already exists"
        )

    # Check if phone already exists (if provided)
    if data.phone:
        existing_phone = db.query(User).filter(User.phone == data.phone).first()
        if existing_phone:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="An account with this phone number already exists"
            )

    # Create user
    user = User(
        email=data.email,
        hashed_password=hash_password(data.password),
        full_name=data.full_name,
        phone=data.phone,
        role=data.role,
        language_pref=data.language_pref,
    )
    db.add(user)
    try:
        db.commit()
    except IntegrityError:
        # A concurrent registration took the email or phone after the checks above.
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="An account with this email or phone number already exists"
        ) from None
    db.refresh(user)

    # Generate token
    access_token = create_access_token({"sub": user.id, "role": user.role})

    return Token(
        access_token=access_token,
        user=UserResponse.model_validate(user)
    )


@router.post("/login", response_model=Token)
def login(data: UserLogin, request: Request, db: Session = Depends(get_db)):
    """Authenticate and return a JWT token."""
    ip = client_ip(request)
    enforce(login_ip_limiter, ip, TOO_MANY_ATTEMPTS)
    enforce(login_limiter, f"{ip}|{data.email.lower()}", TOO_MANY_ATTEMPTS)
    user = db.query(User).filter(User.email == data.email).first()
    if user is None:
        burn_password_check(data.password)
    if not user or not verify_password(data.password, user.hashed_password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password"
        )
    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Account is deactivated"
        )

    access_token = create_access_token({"sub": user.id, "role": user.role})

    return Token(
        access_token=access_token,
        user=UserResponse.model_validate(user)
    )


@router.get("/me", response_model=UserResponse)
def get_profile(current_user: User = Depends(get_current_user)):
    """Get the current user's profile."""
    return UserResponse.model_validate(current_user)


@router.patch("/me", response_model=UserResponse)
def update_profile(
    data: UserUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Update the current user's profile."""
    update_data = data.model_dump(exclude_unset=True)
    new_phone = update_data.get("phone")
    if new_phone and new_phone != current_user.phone:
        taken = db.query(User).filter(User.phone == new_phone, User.id != current_user.id).first()
        if taken:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="An account with this phone number already exists"
            )
    for key, value in update_data.items():
        setattr(current_user, key, value)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="An account with this phone number already exists"
        ) from None
    db.refresh(current_user)
    return UserResponse.model_validate(current_user)
