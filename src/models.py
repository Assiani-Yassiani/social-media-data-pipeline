"""Modèles de données."""

from datetime import datetime
from typing import List, Optional
from pydantic import BaseModel, Field


class Comment(BaseModel):
    """Modèle d'un commentaire."""
    
    text: str
    length: int = 0
    author: Optional[str] = None
    
    def __init__(self, **data):
        super().__init__(**data)
        if self.length == 0:
            object.__setattr__(self, 'length', len(self.text))


class Post(BaseModel):
    """Modèle d'un post Facebook."""
    
    id: str
    author: Optional[str] = None
    text: str
    image_url: Optional[str] = None
    image_path: Optional[str] = None
    comments: List[Comment] = Field(default_factory=list)
    comments_count: int = 0
    search_query: str = ""
    scraped_at: datetime = Field(default_factory=datetime.utcnow)
    
    class Config:
        json_encoders = {
            datetime: lambda v: v.isoformat()
        }


class ScrapingResult(BaseModel):
    """Résultat d'une session de scraping."""
    
    query: str
    posts_collected: int = 0
    comments_collected: int = 0
    images_downloaded: int = 0
    errors: List[str] = Field(default_factory=list)
    duration_seconds: float = 0.0
    started_at: Optional[datetime] = None
    finished_at: Optional[datetime] = None
