"""
API v1 routes
"""

from fastapi import APIRouter
from app.api.v1 import users, threads, versions, auth

api_router = APIRouter()

api_router.include_router(auth.router, prefix="/auth", tags=["auth"])
api_router.include_router(users.router, prefix="/users", tags=["users"])
api_router.include_router(threads.router, prefix="/threads", tags=["threads"])
api_router.include_router(versions.router, prefix="/threads", tags=["versions"])

