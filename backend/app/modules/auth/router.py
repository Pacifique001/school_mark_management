import base64
from fastapi import APIRouter, Depends, File, HTTPException, Request, Response, UploadFile, status
from sqlalchemy.ext.asyncio import AsyncSession
from app.core.db import get_db
from app.core.deps import CurrentUser, get_current_user
from app.core.config import settings
from .schemas import (
    LoginRequest,
    LoginResponse,
    RefreshRequest,
    ChangePasswordRequest,
    ForgotPasswordRequest,
    ResetPasswordRequest,
    ProfileUpdateRequest,
    UserProfileResponse,
)
from .service import AuthService

router = APIRouter(prefix="/auth", tags=["Authentication"])


@router.post("/login", response_model=LoginResponse)
async def login(
    req: LoginRequest,
    request: Request,
    response: Response,
    db: AsyncSession = Depends(get_db),
):
    """Authenticate user with username/email and password."""
    client_ip = request.client.host if request.client else "127.0.0.1"
    auth_service = AuthService(db)
    user_data, access_token, refresh_token = await auth_service.authenticate_user(
        req.username_or_email, req.password, client_ip
    )

    response.set_cookie(
        key="refresh_token",
        value=refresh_token,
        httponly=True,
        samesite="strict",
        secure=(settings.ENVIRONMENT == "production"),
        max_age=settings.REFRESH_TOKEN_EXPIRE_DAYS * 86400,
    )

    return LoginResponse(
        access_token=access_token,
        expires_in_minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES,
        user_id=user_data["id"],
        username=user_data["username"],
        email=user_data.get("email"),
        phone=user_data.get("phone"),
        full_name=user_data["full_name"],
        avatar_url=user_data.get("avatar_url"),
        roles=user_data["roles"],
        permissions=user_data["permissions"],
        must_change_password=user_data["must_change_password"],
    )


@router.post("/refresh")
async def refresh_tokens(
    request: Request,
    response: Response,
    body: RefreshRequest = RefreshRequest(),
    db: AsyncSession = Depends(get_db),
):
    """Refresh access token using httpOnly refresh token cookie or body payload."""
    token = request.cookies.get("refresh_token") or body.refresh_token
    if not token:
        from app.core.errors import UnauthorizedError
        raise UnauthorizedError("No refresh token provided")

    auth_service = AuthService(db)
    new_access, new_refresh = await auth_service.refresh_tokens(token)

    response.set_cookie(
        key="refresh_token",
        value=new_refresh,
        httponly=True,
        samesite="strict",
        secure=(settings.ENVIRONMENT == "production"),
        max_age=settings.REFRESH_TOKEN_EXPIRE_DAYS * 86400,
    )

    return {
        "access_token": new_access,
        "token_type": "bearer",
        "expires_in_minutes": settings.ACCESS_TOKEN_EXPIRE_MINUTES,
    }


@router.post("/logout")
async def logout(response: Response):
    """Logs out user by clearing the refresh token cookie."""
    response.delete_cookie(key="refresh_token")
    return {"message": "Logged out successfully"}


@router.post("/change-password")
async def change_password(
    req: ChangePasswordRequest,
    current_user: CurrentUser = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Change authenticated user's password and clear must_change_password flag."""
    auth_service = AuthService(db)
    await auth_service.change_password(current_user.id, req.old_password, req.new_password)
    return {"message": "Password updated successfully"}


@router.post("/forgot-password")
async def forgot_password(
    req: ForgotPasswordRequest,
    db: AsyncSession = Depends(get_db),
):
    """Request a password reset link via email."""
    auth_service = AuthService(db)
    return await auth_service.request_password_reset(req.username_or_email)


@router.post("/reset-password")
async def reset_password(
    req: ResetPasswordRequest,
    db: AsyncSession = Depends(get_db),
):
    """Complete password reset using reset token."""
    auth_service = AuthService(db)
    await auth_service.reset_password_with_token(req.token, req.new_password)
    return {"message": "Password has been reset successfully. You can now sign in."}


@router.get("/me", response_model=UserProfileResponse)
async def get_my_profile(
    current_user: CurrentUser = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Returns current authenticated user details, profile, assigned roles, and permissions."""
    auth_service = AuthService(db)
    prof = await auth_service.get_profile(current_user.id)
    return UserProfileResponse(
        id=prof["id"],
        username=prof["username"],
        email=prof.get("email"),
        phone=prof.get("phone"),
        full_name=prof["full_name"],
        avatar_url=prof.get("avatar_url"),
        roles=current_user.roles,
        permissions=current_user.permissions,
        is_active=prof["is_active"],
        must_change_password=prof["must_change_password"],
        teacher_id=current_user.teacher_id,
        student_id=current_user.student_id,
    )


@router.patch("/profile", response_model=UserProfileResponse)
async def update_my_profile(
    req: ProfileUpdateRequest,
    current_user: CurrentUser = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Allows any authenticated user/teacher to update their profile details."""
    auth_service = AuthService(db)
    prof = await auth_service.update_profile(current_user.id, req.model_dump(exclude_none=True))
    return UserProfileResponse(
        id=prof["id"],
        username=prof["username"],
        email=prof.get("email"),
        phone=prof.get("phone"),
        full_name=prof["full_name"],
        avatar_url=prof.get("avatar_url"),
        roles=current_user.roles,
        permissions=current_user.permissions,
        is_active=prof["is_active"],
        must_change_password=prof["must_change_password"],
        teacher_id=current_user.teacher_id,
        student_id=current_user.student_id,
    )


@router.post("/profile/avatar")
async def upload_profile_avatar(
    file: UploadFile = File(...),
    current_user: CurrentUser = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Uploads and persists user's profile image (PNG, JPEG, WebP, GIF up to 2MB)."""
    allowed = {"image/png", "image/jpeg", "image/jpg", "image/webp", "image/gif"}
    if file.content_type not in allowed:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Unsupported image format. Please upload PNG, JPEG, WebP, or GIF.",
        )
    raw = await file.read()
    if len(raw) > 2 * 1024 * 1024:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Image size must be 2MB or less.",
        )
    b64 = base64.b64encode(raw).decode("ascii")
    data_url = f"data:{file.content_type};base64,{b64}"
    auth_service = AuthService(db)
    await auth_service.update_profile(current_user.id, {"avatar_url": data_url})
    return {"avatar_url": data_url}
