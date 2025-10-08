
from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, status
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session
from typing import List
import os
import shutil
from datetime import datetime
from pathlib import Path
import io

from database import get_db
from models.user import User
from models.audio import AudioNote
from schemas.audio import AudioNoteResponse, AudioNoteList
from utils.auth import get_current_user
from services.transcription import transcription_service
from services.summarization import summarization_service
from services.pdf_export import pdf_service
from config import settings

router = APIRouter()

@router.post("/upload", response_model=AudioNoteResponse)
async def upload_audio(
    audio: UploadFile = File(...),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Upload audio file"""
    # Validate file type
    allowed_extensions = {'.mp3', '.wav', '.m4a', '.webm', '.ogg'}
    file_ext = Path(audio.filename).suffix.lower()
    
    if file_ext not in allowed_extensions:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"File type {file_ext} not allowed. Allowed types: {', '.join(allowed_extensions)}"
        )
    
    # Generate unique filename
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    safe_filename = f"{current_user.id}_{timestamp}_{audio.filename}"
    filepath = os.path.join(settings.UPLOAD_DIR, safe_filename)
    
    # Save file
    try:
        with open(filepath, "wb") as buffer:
            shutil.copyfileobj(audio.file, buffer)
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to save file: {str(e)}"
        )
    
    # Get file size and duration
    file_size = os.path.getsize(filepath)
    try:
        duration = transcription_service.get_audio_duration(filepath)
    except:
        duration = 0.0
    
    # Create database record
    audio_note = AudioNote(
        user_id=current_user.id,
        filename=audio.filename,
        filepath=filepath,
        duration=duration,
        file_size=file_size,
        status="pending"
    )
    
    db.add(audio_note)
    db.commit()
    db.refresh(audio_note)
    
    return audio_note

@router.get("/", response_model=List[AudioNoteList])
async def get_audio_notes(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Get all audio notes for current user"""
    notes = db.query(AudioNote).filter(
        AudioNote.user_id == current_user.id
    ).order_by(AudioNote.upload_date.desc()).all()
    
    return notes

@router.get("/{note_id}", response_model=AudioNoteResponse)
async def get_audio_note(
    note_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Get specific audio note"""
    note = db.query(AudioNote).filter(
        AudioNote.id == note_id,
        AudioNote.user_id == current_user.id
    ).first()
    
    if not note:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Audio note not found"
        )
    
    return note

@router.post("/{note_id}/transcribe", response_model=AudioNoteResponse)
async def transcribe_audio(
    note_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Transcribe audio file"""
    note = db.query(AudioNote).filter(
        AudioNote.id == note_id,
        AudioNote.user_id == current_user.id
    ).first()
    
    if not note:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Audio note not found"
        )
    
    # Update status
    note.status = "transcribing"
    db.commit()
    
    try:
        # Transcribe
        result = await transcription_service.transcribe_audio(note.filepath)
        
        # Update note
        note.transcript = result["text"]
        note.status = "completed"
        note.processed_at = datetime.now()
        
        db.commit()
        db.refresh(note)
        
        return note
    except Exception as e:
        note.status = "failed"
        db.commit()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Transcription failed: {str(e)}"
        )

@router.post("/{note_id}/summary", response_model=AudioNoteResponse)
async def generate_summary(
    note_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Generate summary from transcript"""
    note = db.query(AudioNote).filter(
        AudioNote.id == note_id,
        AudioNote.user_id == current_user.id
    ).first()
    
    if not note:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Audio note not found"
        )
    
    if not note.transcript:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Transcript not available. Please transcribe first."
        )
    
    try:
        # Generate summary
        summary = await summarization_service.summarize_text(note.transcript)
        topics = await summarization_service.extract_topics(note.transcript)
        
        # Update note
        note.summary = summary
        note.topics = topics
        
        db.commit()
        db.refresh(note)
        
        return note
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Summarization failed: {str(e)}"
        )

@router.post("/{note_id}/minutes", response_model=AudioNoteResponse)
async def generate_minutes(
    note_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Generate meeting minutes"""
    note = db.query(AudioNote).filter(
        AudioNote.id == note_id,
        AudioNote.user_id == current_user.id
    ).first()
    
    if not note:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Audio note not found"
        )
    
    if not note.transcript:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Transcript not available. Please transcribe first."
        )
    
    try:
        # Extract action items and decisions
        action_items = await summarization_service.extract_action_items(note.transcript)
        decisions = await summarization_service.extract_decisions(note.transcript)
        
        # Update note
        note.action_items = action_items
        note.decisions = decisions
        
        db.commit()
        db.refresh(note)
        
        return note
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Minutes generation failed: {str(e)}"
        )

@router.get("/{note_id}/export/pdf")
async def export_pdf(
    note_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Export meeting minutes as PDF"""
    note = db.query(AudioNote).filter(
        AudioNote.id == note_id,
        AudioNote.user_id == current_user.id
    ).first()
    
    if not note:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Audio note not found"
        )
    
    try:
        # Generate PDF
        pdf_bytes = pdf_service.generate_minutes_pdf(
            filename=note.filename,
            transcript=note.transcript,
            summary=note.summary,
            action_items=note.action_items,
            decisions=note.decisions,
            topics=note.topics,
            upload_date=note.upload_date
        )
        
        # Return as streaming response
        return StreamingResponse(
            io.BytesIO(pdf_bytes),
            media_type="application/pdf",
            headers={
                "Content-Disposition": f"attachment; filename=meeting-minutes-{note_id}.pdf"
            }
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"PDF export failed: {str(e)}"
        )

@router.delete("/{note_id}")
async def delete_audio_note(
    note_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Delete audio note"""
    note = db.query(AudioNote).filter(
        AudioNote.id == note_id,
        AudioNote.user_id == current_user.id
    ).first()
    
    if not note:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Audio note not found"
        )
    
    # Delete file from disk
    try:
        if os.path.exists(note.filepath):
            os.remove(note.filepath)
    except Exception as e:
        print(f"Warning: Could not delete file {note.filepath}: {str(e)}")
    
    # Delete from database
    db.delete(note)
    db.commit()
    
    return {"message": "Audio note deleted successfully"}