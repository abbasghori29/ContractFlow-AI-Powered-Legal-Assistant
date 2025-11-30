"""
Thread repository
"""

from typing import Optional, List
from sqlalchemy.orm import Session
from app.models.thread import Thread


class ThreadRepository:
    """Repository for thread operations"""
    
    def __init__(self, db: Session):
        self.db = db
    
    def get_by_id(self, thread_id: int) -> Optional[Thread]:
        """Get thread by ID"""
        return self.db.query(Thread).filter(Thread.id == thread_id).first()
    
    def get_by_user_id(self, user_id: int) -> List[Thread]:
        """Get all threads for a user, most recent first"""
        return self.db.query(Thread).filter(Thread.user_id == user_id).order_by(Thread.created_at.desc()).all()
    
    def search_by_user_id(self, user_id: int, search_query: str) -> List[Thread]:
        """Search threads for a user by title or description"""
        from sqlalchemy import or_
        search_term = f"%{search_query.lower()}%"
        return (
            self.db.query(Thread)
            .filter(Thread.user_id == user_id)
            .filter(
                or_(
                    Thread.title.ilike(search_term),
                    Thread.description.ilike(search_term)
                )
            )
            .order_by(Thread.created_at.desc())
            .all()
        )
    
    def update_title(self, thread_id: int, title: str) -> Optional[Thread]:
        """Update thread title"""
        thread = self.get_by_id(thread_id)
        if thread:
            thread.title = title
            self.db.commit()
            self.db.refresh(thread)
        return thread
    
    def create(self, user_id: int, title: str, description: Optional[str] = None) -> Thread:
        """Create a new thread"""
        thread = Thread(user_id=user_id, title=title, description=description)
        self.db.add(thread)
        self.db.commit()
        self.db.refresh(thread)
        return thread
    
    def update(self, thread_id: int, title: Optional[str] = None, description: Optional[str] = None) -> Optional[Thread]:
        """Update thread"""
        thread = self.get_by_id(thread_id)
        if thread:
            if title is not None:
                thread.title = title
            if description is not None:
                thread.description = description
            self.db.commit()
            self.db.refresh(thread)
        return thread
    
    def delete(self, thread_id: int) -> bool:
        """Delete thread"""
        thread = self.get_by_id(thread_id)
        if thread:
            self.db.delete(thread)
            self.db.commit()
            return True
        return False

