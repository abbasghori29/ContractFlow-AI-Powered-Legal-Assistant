"""
Version management service
"""

from typing import Optional
from sqlalchemy.orm import Session
from app.repositories.version_repository import VersionRepository
from app.repositories.thread_repository import ThreadRepository
from app.services.contract_service import ContractService


class VersionService:
    """Service for version management and contract analysis"""
    
    def __init__(self, db: Session):
        self.db = db
        self.version_repo = VersionRepository(db)
        self.thread_repo = ThreadRepository(db)
        self.contract_service = ContractService()
    
    def create_version_from_text(
        self,
        thread_id: int,
        contract_text: str,
        parent_version_id: Optional[int] = None,
        analyze: bool = True,
        metadata: Optional[dict] = None,
    ) -> dict:
        """Create a new version from contract text"""
        # Verify thread exists
        thread = self.thread_repo.get_by_id(thread_id)
        if not thread:
            raise ValueError(f"Thread {thread_id} not found")
        
        # Analyze contract if requested
        analysis = None
        if analyze:
            analysis = self.contract_service.analyze_contract(contract_text)
        
        # Create version
        version = self.version_repo.create(
            thread_id=thread_id,
            contract_text=contract_text,
            parent_version_id=parent_version_id,
            analysis=analysis,
            metadata=metadata,
        )
        
        return {
            "id": version.id,
            "thread_id": version.thread_id,
            "version_number": version.version_number,
            "parent_version_id": version.parent_version_id,
            "contract_text": version.contract_text,
            "analysis": version.analysis,
            "metadata": version.version_metadata,
            "created_at": version.created_at,
            "updated_at": version.updated_at,
        }
    
    def create_version_from_pdf(
        self,
        thread_id: int,
        file_content: bytes,
        filename: str,
        parent_version_id: Optional[int] = None,
        analyze: bool = True,
        user_prompt: Optional[str] = None,
    ) -> dict:
        """Create a new version from PDF file with optional user prompt"""
        # Extract text from PDF
        extracted_text = self.contract_service.extract_text_from_pdf(file_content)
        
        # If user provided a prompt, combine it with the extracted text
        if user_prompt and user_prompt.strip():
            contract_text = f"[USER INSTRUCTION]: {user_prompt.strip()}\n\n[CONTRACT DOCUMENT]:\n{extracted_text}"
        else:
            contract_text = extracted_text
        
        # Create metadata
        metadata = {
            "filename": filename,
            "file_type": "pdf",
            "text_length": len(extracted_text),
            "user_prompt": user_prompt if user_prompt else None,
        }
        
        result = self.create_version_from_text(
            thread_id=thread_id,
            contract_text=contract_text,
            parent_version_id=parent_version_id,
            analyze=analyze,
            metadata=metadata,
        )
        return result
    
    def reply_to_version(
        self,
        thread_id: int,
        parent_version_id: int,
        new_contract_text: Optional[str] = None,
        analyze: bool = True,
        metadata: Optional[dict] = None,
    ) -> dict:
        """Create a new version by replying to an older version"""
        # Verify parent version exists and belongs to thread
        parent_version = self.version_repo.get_by_id(parent_version_id)
        if not parent_version:
            raise ValueError(f"Parent version {parent_version_id} not found")
        
        if parent_version.thread_id != thread_id:
            raise ValueError(f"Parent version does not belong to thread {thread_id}")
        
        # Verify thread exists
        thread = self.thread_repo.get_by_id(thread_id)
        if not thread:
            raise ValueError(f"Thread {thread_id} not found")
        
        # Use parent's contract text if new text not provided
        contract_text = new_contract_text or parent_version.contract_text
        
        # Analyze with context from parent if requested
        analysis = None
        if analyze:
            # Build context from parent version (include FULL content for contract revision)
            parent_context = ""
            if parent_version.contract_text:
                parent_context += f"=== ORIGINAL USER MESSAGE/CONTRACT TEXT ===\n{parent_version.contract_text}\n=== END ORIGINAL TEXT ===\n"
            if parent_version.analysis:
                parent_context += f"\n=== PREVIOUS AI ANALYSIS/GENERATED CONTRACT ===\n{parent_version.analysis}\n=== END PREVIOUS ANALYSIS ==="
            
            # Use the reply-specific analysis method with context
            analysis = self.contract_service.analyze_reply(contract_text, parent_context)
        
        # Create version
        version = self.version_repo.create(
            thread_id=thread_id,
            contract_text=contract_text,
            parent_version_id=parent_version_id,
            analysis=analysis,
            metadata=metadata,
        )
        
        return {
            "id": version.id,
            "thread_id": version.thread_id,
            "version_number": version.version_number,
            "parent_version_id": version.parent_version_id,
            "contract_text": version.contract_text,
            "analysis": version.analysis,
            "metadata": version.version_metadata,
            "created_at": version.created_at,
            "updated_at": version.updated_at,
        }
    
    def get_version(self, version_id: int) -> Optional[dict]:
        """Get version by ID"""
        version = self.version_repo.get_by_id(version_id)
        if not version:
            return None
        
        return {
            "id": version.id,
            "thread_id": version.thread_id,
            "version_number": version.version_number,
            "parent_version_id": version.parent_version_id,
            "contract_text": version.contract_text,
            "analysis": version.analysis,
            "metadata": version.version_metadata,
            "created_at": version.created_at,
            "updated_at": version.updated_at,
        }
    
    def get_version_history(self, thread_id: int) -> list[dict]:
        """Get version history for a thread"""
        versions = self.version_repo.get_version_history(thread_id)
        return [
            {
                "id": v.id,
                "version_number": v.version_number,
                "parent_version_id": v.parent_version_id,
                "contract_text_preview": v.contract_text[:200] + "..." if len(v.contract_text) > 200 else v.contract_text,
                "has_analysis": bool(v.analysis),
                "metadata": v.version_metadata,
                "created_at": v.created_at,
            }
            for v in versions
        ]
    
    def get_all_versions(self, thread_id: int) -> list[dict]:
        """Get all versions for a thread"""
        versions = self.version_repo.get_by_thread_id(thread_id)
        return [
            {
                "id": v.id,
                "thread_id": v.thread_id,
                "version_number": v.version_number,
                "parent_version_id": v.parent_version_id,
                "contract_text": v.contract_text,
                "analysis": v.analysis,
                "metadata": v.version_metadata,
                "created_at": v.created_at,
                "updated_at": v.updated_at,
            }
            for v in versions
        ]

