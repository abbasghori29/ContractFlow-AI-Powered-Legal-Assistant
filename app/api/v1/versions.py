"""
Version endpoints
"""

from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, status, File, UploadFile
from sqlalchemy.orm import Session
from app.core.database import get_db
from app.services.version_service import VersionService
from app.schemas.version import VersionCreate, VersionReply, VersionResponse, VersionHistoryItem

router = APIRouter()


@router.post("/{thread_id}/versions", response_model=VersionResponse, status_code=status.HTTP_201_CREATED)
def create_version_from_text(
    thread_id: int,
    version: VersionCreate,
    db: Session = Depends(get_db)
):
    """Create a new version from contract text"""
    version_service = VersionService(db)
    
    try:
        result = version_service.create_version_from_text(
            thread_id=thread_id,
            contract_text=version.contract_text,
            analyze=version.analyze,
            metadata=version.metadata,
        )
        return result
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(e)
        )


@router.post("/{thread_id}/versions/upload", response_model=VersionResponse, status_code=status.HTTP_201_CREATED)
async def create_version_from_pdf(
    thread_id: int,
    file: UploadFile = File(...),
    analyze: bool = True,
    user_prompt: Optional[str] = None,
    db: Session = Depends(get_db)
):
    """Create a new version from PDF file with optional user prompt"""
    # Validate file type
    if not file.filename.lower().endswith('.pdf'):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="File must be a PDF. Please upload a .pdf file."
        )
    
    # Read file content
    file_content = await file.read()
    
    if not file_content:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="File is empty or could not be read"
        )
    
    version_service = VersionService(db)
    
    try:
        result = version_service.create_version_from_pdf(
            thread_id=thread_id,
            file_content=file_content,
            filename=file.filename,
            analyze=analyze,
            user_prompt=user_prompt,
        )
        return result
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )


@router.post("/{thread_id}/versions/{parent_version_id}/reply", response_model=VersionResponse, status_code=status.HTTP_201_CREATED)
def reply_to_version(
    thread_id: int,
    parent_version_id: int,
    reply: VersionReply,
    db: Session = Depends(get_db)
):
    """Create a new version by replying to an older version"""
    version_service = VersionService(db)
    
    try:
        result = version_service.reply_to_version(
            thread_id=thread_id,
            parent_version_id=parent_version_id,
            new_contract_text=reply.new_contract_text,
            analyze=reply.analyze,
            metadata=reply.metadata,
        )
        return result
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )


@router.get("/{thread_id}/versions", response_model=List[VersionResponse])
def get_all_versions(thread_id: int, db: Session = Depends(get_db)):
    """Get all versions for a thread"""
    version_service = VersionService(db)
    
    try:
        versions = version_service.get_all_versions(thread_id)
        return versions
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=str(e)
        )


@router.get("/{thread_id}/versions/history", response_model=List[VersionHistoryItem])
def get_version_history(thread_id: int, db: Session = Depends(get_db)):
    """Get version history for a thread"""
    version_service = VersionService(db)
    
    try:
        history = version_service.get_version_history(thread_id)
        return history
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=str(e)
        )


@router.get("/versions/{version_id}", response_model=VersionResponse)
def get_version(version_id: int, db: Session = Depends(get_db)):
    """Get a specific version by ID"""
    version_service = VersionService(db)
    
    version = version_service.get_version(version_id)
    
    if not version:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Version not found"
        )
    
    return version


@router.get("/versions/{version_id}/download")
def download_version(version_id: int, db: Session = Depends(get_db)):
    """Download a specific version as text"""
    from fastapi.responses import PlainTextResponse
    import re
    
    def strip_html_tags(text: str) -> str:
        """Remove HTML tags and convert to plain text"""
        # Remove HTML tags
        text = re.sub(r'<[^>]+>', '', text)
        # Decode common HTML entities
        text = text.replace('&lt;', '<')
        text = text.replace('&gt;', '>')
        text = text.replace('&amp;', '&')
        text = text.replace('&quot;', '"')
        text = text.replace('&#39;', "'")
        text = text.replace('&nbsp;', ' ')
        # Clean up extra whitespace
        text = re.sub(r'\n\s*\n', '\n\n', text)
        return text.strip()
    
    version_service = VersionService(db)
    
    version = version_service.get_version(version_id)
    
    if not version:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Version not found"
        )
    
    # Create download content
    content = f"Version {version['version_number']}\n"
    content += f"Thread ID: {version['thread_id']}\n"
    content += f"Created: {version['created_at']}\n"
    if version['parent_version_id']:
        content += f"Parent Version ID: {version['parent_version_id']}\n"
    content += "\n" + "="*50 + "\n"
    content += "CONTRACT TEXT\n"
    content += "="*50 + "\n\n"
    content += version['contract_text']
    
    if version['analysis']:
        content += "\n\n" + "="*50 + "\n"
        content += "ANALYSIS\n"
        content += "="*50 + "\n\n"
        # Strip HTML tags from analysis before adding to download
        content += strip_html_tags(version['analysis'])
    
    return PlainTextResponse(content, media_type="text/plain")

