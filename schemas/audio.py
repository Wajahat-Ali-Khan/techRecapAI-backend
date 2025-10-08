
from pydantic import BaseModel
from datetime import datetime
from typing import Optional, List

class AudioNoteBase(BaseModel):
    filename: str
    duration: float = 0.0

class AudioNoteCreate(AudioNoteBase):
    filepath: str
    file_size: int

class AudioNoteResponse(BaseModel):
    id: int
    filename: str
    duration: float
    status: str
    upload_date: datetime
    transcript: Optional[str] = None
    summary: Optional[str] = None
    action_items: Optional[List[str]] = None
    decisions: Optional[List[str]] = None
    topics: Optional[List[str]] = None
    processed_at: Optional[datetime] = None
    
    class Config:
        from_attributes = True

class AudioNoteList(BaseModel):
    id: int
    filename: str
    duration: float
    status: str
    upload_date: datetime
    
    class Config:
        from_attributes = True