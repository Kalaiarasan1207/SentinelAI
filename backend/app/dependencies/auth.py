"""Authentication dependency — validates the JWT bearer token on protected routes."""
from fastapi import Depends
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from app.core.security import decode_token
from app.exceptions.custom_exceptions import AuthenticationError
from app.schemas.auth import TokenPayload

_bearer_scheme = HTTPBearer(auto_error=False)


def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(_bearer_scheme),
) -> TokenPayload:
    """Decode and validate the bearer token, returning its payload.

    Raises AuthenticationError (-> 401 via global handler) if the token is
    missing, malformed, expired, or otherwise invalid.
    """
    if credentials is None:
        raise AuthenticationError("Missing authentication credentials")

    payload = decode_token(credentials.credentials)
    if payload is None:
        raise AuthenticationError("Invalid or expired token")

    return TokenPayload(sub=payload["sub"], role=payload["role"], type=payload["type"])


def require_role(*allowed_roles: str):
    """Dependency factory enforcing RBAC on a route: require_role('admin')."""

    def _checker(current_user: TokenPayload = Depends(get_current_user)) -> TokenPayload:
        if current_user.role not in allowed_roles:
            from app.exceptions.custom_exceptions import AuthorizationError

            raise AuthorizationError(
                f"Role '{current_user.role}' is not permitted to access this resource"
            )
        return current_user

    return _checker
