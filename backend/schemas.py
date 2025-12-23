from pydantic import BaseModel
from typing import List, Optional
from datetime import datetime

class NoteCreate(BaseModel):
    title: str
    content: str

class NoteResponse(BaseModel):
    id: int
    title: str
    content: str
    tags: List[str]
    summary: str
    key_points: List[str]
    reading_time: int
    created_at: str

class InsightsResponse(BaseModel):
    total_notes: int
    most_used_tags: List[dict]
    average_reading_time: float
    notes_today: int
