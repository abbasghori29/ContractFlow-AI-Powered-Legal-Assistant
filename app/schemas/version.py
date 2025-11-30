"""
Version schemas
"""

from pydantic import BaseModel
from typing import Optional, Dict, Any
from datetime import datetime


class VersionCreate(BaseModel):
    """Schema for creating a version"""
    contract_text: str
    analyze: bool = True
    metadata: Optional[Dict[str, Any]] = None


class VersionReply(BaseModel):
    """Schema for replying to a version"""
    new_contract_text: Optional[str] = None
    analyze: bool = True
    metadata: Optional[Dict[str, Any]] = None


class VersionResponse(BaseModel):
    """Schema for version response"""
    id: int
    thread_id: int
    version_number: int
    parent_version_id: Optional[int]
    contract_text: str
    analysis: Optional[str]
    metadata: Optional[Dict[str, Any]]
    created_at: datetime
    updated_at: Optional[datetime]


class VersionHistoryItem(BaseModel):
    """Schema for version history item"""
    id: int
    version_number: int
    parent_version_id: Optional[int]
    contract_text_preview: str
    has_analysis: bool
    metadata: Optional[Dict[str, Any]]
    created_at: datetime

