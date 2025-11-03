import os
import secrets
from pathlib import Path
from datetime import datetime
from sqlmodel import Session, select
from app.models.models import TicketAttachment, Ticket
from fastapi import UploadFile, HTTPException
import hashlib
import aiofiles

class AttachmentService:
    """Handle file uploads and attachments"""
    
    UPLOAD_DIR = Path("uploads/attachments")
    MAX_FILE_SIZE = 50 * 1024 * 1024  # 50MB
    ALLOWED_EXTENSIONS = {
        'pdf', 'doc', 'docx', 'xls', 'xlsx', 'ppt', 'pptx',
        'txt', 'csv', 'zip', 'rar', '7z',
        'jpg', 'jpeg', 'png', 'gif', 'bmp',
        'mp4', 'avi', 'mov'
    }
    
    def __init__(self):
        self.UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
    
    @staticmethod
    def _get_file_hash(content: bytes) -> str:
        """Calculate SHA-256 hash of file"""
        return hashlib.sha256(content).hexdigest()
    
    @staticmethod
    def _generate_stored_filename(original_filename: str) -> str:
        """Generate unique filename"""
        ext = original_filename.rsplit('.', 1)[1].lower() if '.' in original_filename else ''
        unique_id = secrets.token_hex(16)
        return f"{unique_id}.{ext}" if ext else unique_id
    
    async def upload_attachment(
        self,
        session: Session,
        ticket_id: int,
        user_id: int,
        file: UploadFile
    ) -> TicketAttachment:
        """Upload file attachment to ticket"""
        
        # Verify ticket exists
        ticket = session.get(Ticket, ticket_id)
        if not ticket:
            raise HTTPException(status_code=404, detail="Ticket not found")
        
        # Check file extension
        ext = file.filename.rsplit('.', 1)[1].lower() if '.' in file.filename else ''
        if ext not in self.ALLOWED_EXTENSIONS:
            raise HTTPException(
                status_code=400,
                detail=f"File type .{ext} not allowed. Allowed types: {', '.join(self.ALLOWED_EXTENSIONS)}"
            )
        
        # Read file content
        content = await file.read()
        file_size = len(content)
        
        # Check file size
        if file_size > self.MAX_FILE_SIZE:
            raise HTTPException(
                status_code=400,
                detail=f"File too large. Maximum size: {self.MAX_FILE_SIZE / (1024*1024):.0f}MB"
            )
        
        # Calculate hash
        file_hash = self._get_file_hash(content)
        
        # Save file
        stored_filename = self._generate_stored_filename(file.filename)
        file_path = self.UPLOAD_DIR / stored_filename
        
        async with aiofiles.open(file_path, 'wb') as f:
            await f.write(content)
        
        # Create attachment record
        attachment = TicketAttachment(
            ticket_id=ticket_id,
            uploaded_by=user_id,
            original_filename=file.filename,
            stored_filename=stored_filename,
            file_size=file_size,
            mime_type=file.content_type or 'application/octet-stream',
            file_hash=file_hash,
            storage_provider="local",
            storage_path=str(file_path),
            is_safe=True,
            uploaded_at=datetime.utcnow()
        )
        
        session.add(attachment)
        ticket.updated_at = datetime.utcnow()
        session.commit()
        session.refresh(attachment)
        
        return attachment
    
    @staticmethod
    def get_ticket_attachments(session: Session, ticket_id: int) -> list[TicketAttachment]:
        """Get all attachments for ticket"""
        
        attachments = session.exec(
            select(TicketAttachment).where(
                TicketAttachment.ticket_id == ticket_id,
                TicketAttachment.is_deleted == False
            ).order_by(TicketAttachment.uploaded_at.desc())
        ).all()
        
        return attachments
    
    @staticmethod
    def delete_attachment(session: Session, attachment_id: int) -> bool:
        """Soft delete attachment"""
        
        attachment = session.get(TicketAttachment, attachment_id)
        if not attachment:
            raise HTTPException(status_code=404, detail="Attachment not found")
        
        attachment.is_deleted = True
        attachment.deleted_at = datetime.utcnow()
        session.commit()
        
        return True

attachment_service = AttachmentService()
