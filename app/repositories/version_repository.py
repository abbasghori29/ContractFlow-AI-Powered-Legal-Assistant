"""
Version repository
"""

from typing import Optional, List
from sqlalchemy.orm import Session
from sqlalchemy import func
from app.models.version import Version


class VersionRepository:
    """Repository for version operations"""
    
    def __init__(self, db: Session):
        self.db = db
    
    def get_by_id(self, version_id: int) -> Optional[Version]:
        """Get version by ID"""
        return self.db.query(Version).filter(Version.id == version_id).first()
    
    def get_by_thread_id(self, thread_id: int) -> List[Version]:
        """Get all versions for a thread"""
        return self.db.query(Version).filter(Version.thread_id == thread_id).order_by(Version.version_number).all()
    
    def get_latest_version(self, thread_id: int) -> Optional[Version]:
        """Get the latest version for a thread"""
        return (
            self.db.query(Version)
            .filter(Version.thread_id == thread_id)
            .order_by(Version.version_number.desc())
            .first()
        )
    
    def get_next_version_number(self, thread_id: int) -> int:
        """Get the next version number for a thread"""
        max_version = (
            self.db.query(func.max(Version.version_number))
            .filter(Version.thread_id == thread_id)
            .scalar()
        )
        return (max_version or 0) + 1
    
    def create(
        self,
        thread_id: int,
        contract_text: str,
        parent_version_id: Optional[int] = None,
        analysis: Optional[str] = None,
        metadata: Optional[dict] = None,
        version_number: Optional[int] = None,
    ) -> Version:
        """Create a new version"""
        if version_number is None:
            version_number = self.get_next_version_number(thread_id)
        
        version = Version(
            thread_id=thread_id,
            parent_version_id=parent_version_id,
            version_number=version_number,
            contract_text=contract_text,
            analysis=analysis,
            version_metadata=metadata or {},
        )
        self.db.add(version)
        self.db.commit()
        self.db.refresh(version)
        return version
    
    def get_version_history(self, thread_id: int) -> List[Version]:
        """Get version history with parent relationships"""
        return self.db.query(Version).filter(Version.thread_id == thread_id).order_by(Version.created_at).all()

