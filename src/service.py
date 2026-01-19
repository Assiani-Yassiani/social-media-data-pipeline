"""Service principal de collecte Facebook."""

import json
from datetime import datetime
from typing import List, Optional
from dataclasses import dataclass, field

from src.scraper import FacebookScraper
from src.repository import MongoRepository
from src.models import Post
from src.logger import LoggerMixin


@dataclass
class CollectionStats:
    """Statistiques de collecte."""
    
    posts_collected: int = 0
    comments_collected: int = 0
    images_downloaded: int = 0
    errors: List[str] = field(default_factory=list)
    start_time: Optional[datetime] = None
    end_time: Optional[datetime] = None
    
    @property
    def duration(self) -> float:
        """Durée en secondes."""
        if self.start_time and self.end_time:
            return (self.end_time - self.start_time).total_seconds()
        return 0.0
    
    def to_dict(self) -> dict:
        """Convertir en dictionnaire."""
        return {
            "posts_collected": self.posts_collected,
            "comments_collected": self.comments_collected,
            "images_downloaded": self.images_downloaded,
            "errors": len(self.errors),
            "duration_seconds": self.duration,
        }


class FacebookCollector(LoggerMixin):
    """Service de collecte de données Facebook."""
    
    def __init__(self):
        self._scraper: Optional[FacebookScraper] = None
        self._repository: Optional[MongoRepository] = None
    
    @property
    def scraper(self) -> FacebookScraper:
        """Scraper Facebook (lazy loading)."""
        if self._scraper is None:
            self._scraper = FacebookScraper()
        return self._scraper
    
    @property
    def repository(self) -> MongoRepository:
        """Repository MongoDB (lazy loading)."""
        if self._repository is None:
            self._repository = MongoRepository()
        return self._repository
    
    def collect(
        self,
        query: str,
        max_posts: int = 50,
        save_to_db: bool = True
    ) -> CollectionStats:
        """
        Collecter les posts Facebook.
        
        Args:
            query: Requête de recherche
            max_posts: Nombre maximum de posts
            save_to_db: Sauvegarder dans MongoDB
            
        Returns:
            CollectionStats: Statistiques de collecte
        """
        stats = CollectionStats(start_time=datetime.utcnow())
        
        self.logger.info(f"Démarrage collecte: '{query}' (max: {max_posts})")
        
        try:
            for post in self.scraper.search(query, max_posts):
                stats.posts_collected += 1
                stats.comments_collected += post.comments_count
                
                if post.image_path:
                    stats.images_downloaded += 1
                
                if save_to_db:
                    self.repository.save(post)
                    
        except Exception as e:
            self.logger.error(f"Erreur collecte: {e}")
            stats.errors.append(str(e))
        
        stats.end_time = datetime.utcnow()
        
        self.logger.info(
            f"Collecte terminée: {stats.posts_collected} posts, "
            f"{stats.comments_collected} commentaires, "
            f"{stats.duration:.1f}s"
        )
        
        return stats
    
    def get_posts(
        self,
        query: Optional[str] = None,
        limit: int = 100
    ) -> List[Post]:
        """Récupérer les posts depuis MongoDB."""
        if query:
            return self.repository.find_by_query(query, limit)
        return self.repository.find_all(limit)
    
    def export_json(
        self,
        filepath: str,
        query: Optional[str] = None
    ) -> int:
        """Exporter les posts en JSON."""
        posts = self.get_posts(query)
        
        data = {
            "exported_at": datetime.utcnow().isoformat(),
            "query": query,
            "count": len(posts),
            "posts": [post.model_dump(mode="json") for post in posts]
        }
        
        with open(filepath, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
        
        self.logger.info(f"Export: {len(posts)} posts → {filepath}")
        return len(posts)
    
    def stats(self) -> dict:
        """Obtenir les statistiques de la base."""
        return self.repository.stats()
    
    def close(self) -> None:
        """Libérer les ressources."""
        if self._scraper:
            self._scraper.close()
        if self._repository:
            self._repository.close()
    
    def __enter__(self):
        return self
    
    def __exit__(self, *args):
        self.close()
