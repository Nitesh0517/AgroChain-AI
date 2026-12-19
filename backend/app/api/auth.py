"""Authentication router: register, login, current user."""

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.security import create_access_token, get_current_user, hash_password, verify_password
from app.models.models import FarmerProfile, Notification, User
from app.schemas.schemas import AuthResponse, LoginRequest, RegisterRequest, UserOut

router = APIRouter(prefix="/api/auth", tags=["Authentication"])

STATE_COORDS = {
    "West Bengal": (26.7271, 88.3953),
    "Jharkhand": (23.3441, 85.3096),
    "Bihar": (25.5941, 85.1376),
    "Maharashtra": (19.9975, 73.7898),
    "Delhi": (28.7041, 77.1025),
    "Karnataka": (12.9716, 77.5946),
    "Punjab": (31.6340, 74.8723),
    "Uttar Pradesh": (26.8467, 80.9462),
}


@router.post("/register", response_model=AuthResponse, status_code=status.HTTP_201_CREATED)
def register_farmer(payload: RegisterRequest, db: Session = Depends(get_db)):
    email = payload.email.lower().strip()
    existing = db.query(User).filter(User.email == email).first()
    if existing:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="An account with this email already exists.",
        )

    user = User(
        email=email,
        mobile_number=payload.mobile_number.strip(),
        full_name=payload.full_name.strip(),
        password_hash=hash_password(payload.password),
        role="farmer",
        is_active=True,
    )
    db.add(user)
    db.flush()

    lat, lng = STATE_COORDS.get(payload.state, (26.7271, 88.3953))
    profile = FarmerProfile(
        user_id=user.id,
        state=payload.state.strip(),
        district=payload.district.strip(),
        village=payload.village.strip(),
        preferred_language=payload.preferred_language,
        farm_size_acres=payload.farm_size_acres,
        primary_crops=payload.primary_crops or ["Tomato"],
        latitude=lat,
        longitude=lng,
    )
    db.add(profile)
    db.add(
        Notification(
            user_id=user.id,
            title="Welcome to AgroChain AI",
            message="Your account is ready. Add your farm plots and explore demo market intelligence, price forecasts, and logistics.",
            category="system",
            severity="success",
            is_demo=False,
        )
    )
    db.commit()
    db.refresh(user)

    token = create_access_token(subject=str(user.id), role=user.role)
    return AuthResponse(access_token=token, user=UserOut.model_validate(user))


@router.post("/login", response_model=AuthResponse)
def login(payload: LoginRequest, db: Session = Depends(get_db)):
    email = payload.email.lower().strip()
    user = db.query(User).filter(User.email == email).first()
    if not user or not verify_password(payload.password, user.password_hash):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password.",
        )
    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Account is deactivated.",
        )

    token = create_access_token(subject=str(user.id), role=user.role)
    return AuthResponse(access_token=token, user=UserOut.model_validate(user))


@router.get("/me", response_model=UserOut)
def get_me(current_user: User = Depends(get_current_user)):
    return UserOut.model_validate(current_user)
