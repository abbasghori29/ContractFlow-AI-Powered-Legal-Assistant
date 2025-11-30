"""
Version model
"""

from sqlalchemy import Column, Integer, String, Text, DateTime, ForeignKey, JSON
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from app.core.database import Base


class Version(Base):
    """Contract version model"""
    
    __tablename__ = "versions"
    
    id = Column(Integer, primary_key=True, index=True)
    thread_id = Column(Integer, ForeignKey("threads.id", ondelete="CASCADE"), nullable=False, index=True)
    parent_version_id = Column(Integer, ForeignKey("versions.id", ondelete="SET NULL"), nullable=True, index=True)
    version_number = Column(Integer, nullable=False, index=True)
    
    # Contract content
    contract_text = Column(Text, nullable=False)
    analysis = Column(Text, nullable=True)  # LLM analysis result
    
    # Metadata (renamed to avoid SQLAlchemy reserved word conflict)
    version_metadata = Column(JSON, nullable=True)  # Store additional metadata like filename, file_type, etc.
    
    # Timestamps
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())
    
    # Relationships
    thread = relationship("Thread", back_populates="versions")
    parent_version = relationship("Version", remote_side=[id], backref="child_versions")

