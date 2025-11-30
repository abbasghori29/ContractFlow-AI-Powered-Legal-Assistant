"""
Thread schemas
"""

from pydantic import BaseModel
from typing import Optional
from datetime import datetime


class ThreadCreate(BaseModel):
    """Schema for creating a thread"""
    title: str
    description: Optional[str] = None


class ThreadUpdate(BaseModel):
    """Schema for updating a thread"""
    title: Optional[str] = None
    description: Optional[str] = None


class ThreadResponse(BaseModel):
    """Schema for thread response"""
    id: int
    user_id: int
    title: str
    description: Optional[str]
    created_at: datetime
    updated_at: Optional[datetime]
    
    class Config:
        from_attributes = True

