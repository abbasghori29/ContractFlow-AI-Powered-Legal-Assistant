"""
API dependencies
"""

from typing import Generator
from fastapi import Depends, HTTPException, status
from sqlalchemy.orm import Session
from app.core.database import get_db
from app.repositories.user_repository import UserRepository
from app.repositories.thread_repository import ThreadRepository
from app.repositories.version_repository import VersionRepository
from app.services.version_service import VersionService


def get_user_repository(db: Session = Depends(get_db)) -> Generator[UserRepository, None, None]:
    """Dependency for user repository"""
    yield UserRepository(db)


def get_thread_repository(db: Session = Depends(get_db)) -> Generator[ThreadRepository, None, None]:
    """Dependency for thread repository"""
    yield ThreadRepository(db)


def get_version_repository(db: Session = Depends(get_db)) -> Generator[VersionRepository, None, None]:
    """Dependency for version repository"""
    yield VersionRepository(db)


def get_version_service(db: Session = Depends(get_db)) -> Generator[VersionService, None, None]:
    """Dependency for version service"""
    yield VersionService(db)

