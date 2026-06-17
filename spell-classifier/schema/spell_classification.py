from pydantic import BaseModel
from typing import Optional

class SpellClassification(BaseModel):
    element: str
    signs: list[str]
    quality: int
    stability: int
    force: int
    confidence: int
    spellName: Optional[str] = None
    diagnostics: Optional[list[str]] = None
    timestamp: Optional[int] = None
