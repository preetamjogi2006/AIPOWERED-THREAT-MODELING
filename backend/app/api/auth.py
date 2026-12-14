"""Auth routes: login, register, forgot/reset password, profile."""
import hashlib
import logging
import re
import secrets
import smtplib
from datetime import datetime, timedelta
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from typing import Optional

from fastapi import APIRouter, Depends, Form, HTTPException, status
from fastapi.security import OAuth2PasswordRequestForm
from pydantic import BaseModel, EmailStr
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.database import get_db
from app.core.security import (
    create_access_token,
    get_current_user,
    hash_password,
    require_admin,
    verify_password,
)
from app.models.user import PasswordResetToken, User

logger = logging.getLogger(__name__)
settings = get_settings()
router = APIRouter(prefix="/api/auth", tags=["Authentication"])


def validate_password_strength(password: str) -> None:
    """Enforce strong password rules."""
    errors = []
    if len(password) < 8:
        errors.append("at least 8 characters")
    if not re.search(r"[A-Z]", password):
        errors.append("one uppercase letter")
    if not re.search(r"[a-z]", password):
        errors.append("one lowercase letter")
    if not re.search(r"\d", password):
        errors.append("one number")
    if not re.search(r"[^A-Za-z0-9]", password):
        errors.append("one special character")
    if errors:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Password must contain {', '.join(errors)}.",
        )


def _hash_reset_token(raw_token: str) -> str:
    return hashlib.sha256(raw_token.encode("utf-8")).hexdigest()


def _send_reset_email(to_email: str, full_name: Optional[str], reset_link: str) -> bool:
    """Send password reset email via SMTP if configured."""
    if not settings.SMTP_USER or not settings.SMTP_PASSWORD:
        logger.warning("SMTP not configured; cannot dispatch password reset email.")
        return False

    name = full_name or "SecuraEmbed User"
    html = f"""
    <html><body style="font-family:Arial,sans-serif;background:#080F1D;color:#E2E8F0;padding:24px;">
      <div style="max-width:560px;margin:0 auto;background:#1E293B;border:1px solid #334155;border-radius:10px;padding:24px;">
        <h2 style="color:#12B8D0;margin:0 0 12px;">SecuraEmbed Password Reset</h2>
        <p style="color:#E2E8F0;font-size:14px;">Hello {name},</p>
        <p style="color:#94A3B8;font-size:14px;">We received a request to reset your SecuraEmbed password. Click the button below to set a new password (valid for 30 minutes, single-use):</p>
        <p style="margin:24px 0;">
          <a href="{reset_link}" style="background:#06B6D4;color:#080F1D;font-weight:bold;padding:12px 20px;border-radius:6px;text-decoration:none;display:inline-block;">Reset Password</a>
        </p>
        <p style="color:#94A3B8;font-size:12px;">If you did not request this, you can safely ignore this email.</p>
      </div>
    </body></html>
    """
    msg = MIMEMultipart("alternative")
    msg["Subject"] = "[SecuraEmbed] Password Reset Request"
    msg["From"] = settings.EMAIL_FROM
    msg["To"] = to_email
    msg.attach(MIMEText(html, "html"))

    try:
        with smtplib.SMTP(settings.SMTP_HOST, settings.SMTP_PORT, timeout=10) as server:
            server.starttls()
            server.login(settings.SMTP_USER, settings.SMTP_PASSWORD)
            server.sendmail(settings.SMTP_USER, to_email, msg.as_string())
        return True
    except Exception as exc:
        logger.error(f"Failed to send password reset email: {exc}")
        return False


class RegisterRequest(BaseModel):
    username: str
    email: EmailStr
    password: str
    full_name: str
    phone: Optional[str] = None
    role: str = "cctv_owner"


class ForgotPasswordRequest(BaseModel):
    email: EmailStr


class ResetPasswordRequest(BaseModel):
    token: str
    new_password: str


class UserResponse(BaseModel):
    id: int
    username: str
    email: str
    role: str
    full_name: Optional[str]
    phone: Optional[str]
    is_active: int

    class Config:
        from_attributes = True


@router.post("/token")
def login(
    form: OAuth2PasswordRequestForm = Depends(),
    remember_me: bool = Form(True),
    db: Session = Depends(get_db),
):
    user = db.query(User).filter(
        (User.username == form.username) | (User.email == form.username),
        User.is_active == 1,
    ).first()
    if not user or not verify_password(form.password, user.password_hash):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid username or password",
            headers={"WWW-Authenticate": "Bearer"},
        )
    expires = (
        timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)
        if remember_me
        else timedelta(minutes=60)
    )
    token = create_access_token({"sub": str(user.id), "role": user.role}, expires_delta=expires)
    return {
        "access_token": token,
        "token_type": "bearer",
        "user": {
            "id": user.id,
            "username": user.username,
            "email": user.email,
            "role": user.role,
            "full_name": user.full_name,
        },
    }


@router.post("/register", response_model=UserResponse)
def register(req: RegisterRequest, db: Session = Depends(get_db)):
    username = req.username.strip()
    full_name = req.full_name.strip()
    email = req.email.strip().lower()

    if len(full_name) < 2:
        raise HTTPException(400, "Full name must be at least 2 characters.")
    if len(username) < 3 or not re.match(r"^[A-Za-z0-9_.-]+$", username):
        raise HTTPException(400, "Username must be at least 3 characters (letters, numbers, _, ., -).")

    if req.role == "central_authority_admin":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Self-registration as Central Authority Admin requires administrator approval. Please register as CCTV Owner / Security Operator.",
        )
    if req.role != "cctv_owner":
        raise HTTPException(400, "Invalid role")

    validate_password_strength(req.password)

    if db.query(User).filter(User.email == email).first():
        raise HTTPException(400, "Email address is already registered.")
    if db.query(User).filter(User.username == username).first():
        raise HTTPException(400, "Username is already taken.")

    user = User(
        username=username,
        email=email,
        password_hash=hash_password(req.password),
        role="cctv_owner",
        full_name=full_name,
        phone=req.phone,
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    return user


@router.post("/forgot-password")
def forgot_password(req: ForgotPasswordRequest, db: Session = Depends(get_db)):
    email = req.email.strip().lower()
    user = db.query(User).filter(User.email == email, User.is_active == 1).first()

    if user:
        # Invalidate previous unused tokens for this user
        db.query(PasswordResetToken).filter(
            PasswordResetToken.user_id == user.id,
            PasswordResetToken.used == 0,
        ).update({"used": 1})

        raw_token = secrets.token_urlsafe(32)
        token_record = PasswordResetToken(
            user_id=user.id,
            token_hash=_hash_reset_token(raw_token),
            expires_at=datetime.utcnow() + timedelta(minutes=30),
            used=0,
        )
        db.add(token_record)
        db.commit()

        reset_link = f"{settings.FRONTEND_URL.rstrip('/')}/reset-password?token={raw_token}"
        _send_reset_email(user.email, user.full_name, reset_link)

    # Always return generic message so registered emails are never enumerated
    return {
        "message": "If an account with that email exists, a password reset link has been sent.",
        "smtp_configured": bool(settings.SMTP_USER and settings.SMTP_PASSWORD),
    }


@router.post("/reset-password")
def reset_password(req: ResetPasswordRequest, db: Session = Depends(get_db)):
    validate_password_strength(req.new_password)
    token_hash = _hash_reset_token(req.token.strip())
    record = db.query(PasswordResetToken).filter(
        PasswordResetToken.token_hash == token_hash,
        PasswordResetToken.used == 0,
    ).first()

    if not record or record.expires_at < datetime.utcnow():
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid or expired password reset token.",
        )

    user = db.query(User).filter(User.id == record.user_id, User.is_active == 1).first()
    if not user:
        raise HTTPException(status_code=400, detail="Invalid or expired password reset token.")

    user.password_hash = hash_password(req.new_password)
    record.used = 1
    db.commit()
    return {"message": "Password has been reset successfully. You can now log in."}


@router.get("/me", response_model=UserResponse)
def me(current_user: User = Depends(get_current_user)):
    return current_user


@router.get("/users", response_model=list[UserResponse])
def list_users(db: Session = Depends(get_db), admin=Depends(require_admin)):
    return db.query(User).all()
