"""Service and repository dependency providers.

Centralizing dependency construction here means endpoints only ever
depend on abstractions (e.g. `AuthService`), and swapping an
implementation (e.g. for tests) means changing one factory function.
"""
from fastapi import Depends
from sqlalchemy.orm import Session

from app.dependencies.database import get_db
from app.repositories.user_repository import UserRepository
from app.services.auth_service import AuthService


def get_user_repository(db: Session = Depends(get_db)) -> UserRepository:
    return UserRepository(db)


def get_auth_service(
    user_repository: UserRepository = Depends(get_user_repository),
) -> AuthService:
    return AuthService(user_repository)
