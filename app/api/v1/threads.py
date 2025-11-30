"""
Thread endpoints
"""

from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from pydantic import BaseModel
from app.core.database import get_db
from app.repositories.thread_repository import ThreadRepository
from app.repositories.user_repository import UserRepository
from app.schemas.thread import ThreadCreate, ThreadUpdate, ThreadResponse
from app.services.thread_title_service import ThreadTitleService

router = APIRouter()


class GenerateTitleRequest(BaseModel):
    """Request to generate thread title"""
    first_message: str


@router.post("/", response_model=ThreadResponse, status_code=status.HTTP_201_CREATED)
def create_thread(
    thread: ThreadCreate,
    user_id: int,
    db: Session = Depends(get_db)
):
    """Create a new thread for a user"""
    user_repo = UserRepository(db)
    thread_repo = ThreadRepository(db)
    
    # Verify user exists
    user = user_repo.get_by_id(user_id)
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found"
        )
    
    new_thread = thread_repo.create(
        user_id=user_id,
        title=thread.title,
        description=thread.description
    )
    return new_thread


@router.get("/", response_model=List[ThreadResponse])
def get_user_threads(user_id: int, search: Optional[str] = None, db: Session = Depends(get_db)):
    """Get all threads for a user, optionally filtered by search query"""
    user_repo = UserRepository(db)
    thread_repo = ThreadRepository(db)
    
    # Verify user exists
    user = user_repo.get_by_id(user_id)
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found"
        )
    
    # If search query provided, search threads; otherwise get all
    if search and search.strip():
        threads = thread_repo.search_by_user_id(user_id, search.strip())
    else:
        threads = thread_repo.get_by_user_id(user_id)
    
    return threads


@router.get("/{thread_id}", response_model=ThreadResponse)
def get_thread(thread_id: int, db: Session = Depends(get_db)):
    """Get thread by ID"""
    thread_repo = ThreadRepository(db)
    thread = thread_repo.get_by_id(thread_id)
    
    if not thread:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Thread not found"
        )
    
    return thread


@router.put("/{thread_id}", response_model=ThreadResponse)
def update_thread(
    thread_id: int,
    thread_update: ThreadUpdate,
    db: Session = Depends(get_db)
):
    """Update a thread"""
    thread_repo = ThreadRepository(db)
    thread = thread_repo.update(
        thread_id=thread_id,
        title=thread_update.title,
        description=thread_update.description
    )
    
    if not thread:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Thread not found"
        )
    
    return thread


@router.delete("/{thread_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_thread(thread_id: int, db: Session = Depends(get_db)):
    """Delete a thread"""
    thread_repo = ThreadRepository(db)
    success = thread_repo.delete(thread_id)
    
    if not success:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Thread not found"
        )


@router.post("/{thread_id}/generate-title")
def generate_thread_title(
    thread_id: int,
    request: GenerateTitleRequest,
    db: Session = Depends(get_db)
):
    """Generate a thread title based on the first user message"""
    thread_repo = ThreadRepository(db)
    
    # Verify thread exists
    thread = thread_repo.get_by_id(thread_id)
    if not thread:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Thread not found"
        )
    
    # Generate title using LLM - pass the exact first user message
    title_service = ThreadTitleService()
    try:
        # Use the exact first_message from the request
        user_first_message = request.first_message.strip()
        print(f"Generating title for thread {thread_id} from user message: '{user_first_message[:100]}'")
        new_title = title_service.generate_title(user_first_message)
        
        # Update thread title
        updated_thread = thread_repo.update_title(thread_id, new_title)
        
        return ThreadResponse(
            id=updated_thread.id,
            user_id=updated_thread.user_id,
            title=updated_thread.title,
            description=updated_thread.description,
            created_at=updated_thread.created_at,
            updated_at=updated_thread.updated_at
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error generating title: {str(e)}"
        )

