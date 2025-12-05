# models.py
from pydantic import BaseModel, Field, validator
from typing import List, Optional, Any

class InputRecord(BaseModel):
    id: str
    brand: str
    model: Optional[Any]  # может быть null, строка, или что угодно
    partName: str
    partNumber: str | None = None
    path: List[str]

class SynonymsResponse(BaseModel):
    synonyms: List[str] = Field(..., min_items=7, max_items=7)

    @validator('synonyms')
    def no_empty_or_whitespace_only(cls, v):
        cleaned = [s.strip() for s in v]
        if any(s == "" for s in cleaned):
            raise ValueError("Синоним не может быть пустым или содержать только пробелы")
        return cleaned

class OutputRecord(InputRecord):
    synonyms: List[str]