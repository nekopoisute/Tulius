# backend/models.py
from pydantic import BaseModel
from typing import Optional

class TagOut(BaseModel):
    id: int
    name: str
    color: str
    created_by: str

class TagCreate(BaseModel):
    name: str
    color: str = "#6366f1"

class ImageTagOut(BaseModel):
    tag: TagOut
    confidence: float

class ImageOut(BaseModel):
    id: int
    file_path: str
    width: Optional[int]
    height: Optional[int]
    indexed_at: Optional[str]
    is_missing: bool
    tags: list[ImageTagOut] = []

class ScanStatus(BaseModel):
    running: bool
    total: int
    processed: int
    current_file: Optional[str]
