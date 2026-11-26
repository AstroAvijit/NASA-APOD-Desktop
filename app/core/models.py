from dataclasses import dataclass
from typing import Optional

@dataclass(frozen=True)
class ApodItem:
    date: str
    title: str
    explanation: str
    media_type: str
    image_url: Optional[str]
    page_url: Optional[str] = None
    copyright: Optional[str] = None

@dataclass(frozen=True)
class UpdateResult:
    success: bool
    message: str
    item: Optional[ApodItem] = None
