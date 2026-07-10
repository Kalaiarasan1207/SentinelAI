"""Authentication endpoints.

Sprint 1 scope: login only (mock-fallback capable, see AuthService). No
registration endpoint yet — user creation will be introduced alongside
RBAC user-management in a later sprint.
"""
from fastapi import APIRouter, Depends

from app.dependencies.auth import get_current_user
from app.dependencies.services import get_auth_service
from app.schemas.auth import LoginRequest, TokenPayload, TokenResponse
from app.services.auth_service import AuthService

router = APIRouter()


@router.post("/auth/login", response_model=TokenResponse, tags=["Authentication"])
def login(payload: LoginRequest, auth_service: AuthService = Depends(get_auth_service)) -> TokenResponse:
    """Authenticate with username/password and receive a JWT token pair."""
    return auth_service.authenticate(payload.username, payload.password)


@router.get("/auth/me", response_model=TokenPayload, tags=["Authentication"])
def get_me(current_user: TokenPayload = Depends(get_current_user)) -> TokenPayload:
    """Return the identity encoded in the caller's bearer token."""
    return current_user
