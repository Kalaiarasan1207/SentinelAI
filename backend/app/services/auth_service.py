"""Authentication service.

Sprint 1 scope: authentication FOUNDATION only.
- Real users found in the database are authenticated against their stored
  bcrypt hash.
- If no matching DB user exists, we fall back to a single configured mock
  admin account (env-driven) so the login endpoint and JWT issuance can be
  exercised end-to-end before a registration flow exists.
This fallback is intentionally isolated here so it can be deleted in one
place once Sprint 2+ introduces real user registration/management.
"""
from typing import Optional

from app.config.settings import get_settings
from app.core.security import create_access_token, create_refresh_token, verify_password
from app.exceptions.custom_exceptions import AuthenticationError
from app.logging.logger import get_logger
from app.repositories.user_repository import UserRepository
from app.schemas.auth import TokenResponse

logger = get_logger(__name__)
settings = get_settings()


class AuthService:
    def __init__(self, user_repository: UserRepository) -> None:
        self.user_repository = user_repository

    def authenticate(self, username: str, password: str) -> TokenResponse:
        user = self.user_repository.get_by_username(username)

        if user is not None:
            if not user.is_active or not verify_password(password, user.hashed_password):
                logger.warning("Failed login attempt for user '%s'", username)
                raise AuthenticationError("Invalid username or password")
            subject, role = str(user.id), user.role
        else:
            subject, role = self._authenticate_mock_admin(username, password)

        access_token = create_access_token(subject=subject, role=role)
        refresh_token = create_refresh_token(subject=subject, role=role)
        logger.info("User '%s' authenticated successfully", username)

        return TokenResponse(
            access_token=access_token,
            refresh_token=refresh_token,
            role=role,
        )

    def _authenticate_mock_admin(self, username: str, password: str) -> tuple[str, str]:
        """Sprint-1-only fallback so /auth/login is testable pre-registration."""
        if username == settings.MOCK_ADMIN_USERNAME and password == settings.MOCK_ADMIN_PASSWORD:
            return "mock-admin", settings.MOCK_ADMIN_ROLE
        logger.warning("Failed login attempt for unknown user '%s'", username)
        raise AuthenticationError("Invalid username or password")
