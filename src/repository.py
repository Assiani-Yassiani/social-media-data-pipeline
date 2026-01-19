"""Repository MongoDB pour les posts Facebook."""

from typing import List, Optional
from datetime import datetime
from pymongo import MongoClient, DESCENDING
from pymongo.collection import Collection
from pymongo.database import Database

from src.models import Post, Comment
from src.logger import LoggerMixin
from src.exceptions import DatabaseError
from config import get_config


class MongoRepository(LoggerMixin):
    """Repository pour stocker les posts dans MongoDB."""
    
    def __init__(self):
        config = get_config()
        self.uri = config.mongodb.uri
        self.db_name = config.mongodb.database
        
        self._client: Optional[MongoClient] = None
        self._db: Optional[Database] = None
        self._collection: Optional[Collection] = None
    
    def _connect(self) -> None:
        """Établir la connexion MongoDB."""
        if self._client is None:
            try:
                self._client = MongoClient(self.uri, serverSelectionTimeoutMS=5000)
                self._client.server_info()
                self._db = self._client[self.db_name]
                self._collection = self._db['posts']
                
              
                self._collection.create_index([('id', 1)], unique=True)
                self._collection.create_index([('search_query', 1)])
                self._collection.create_index([('scraped_at', DESCENDING)])
                
                self.logger.info(f"Connecté à MongoDB: {self.db_name}")
                
            except Exception as e:
                self.logger.error(f"Erreur connexion MongoDB: {e}")
                raise DatabaseError(str(e))
    
    @property
    def collection(self) -> Collection:
        """Obtenir la collection (lazy loading)."""
        if self._collection is None:
            self._connect()
        return self._collection
    
    def save(self, post: Post) -> bool:
        """
        Sauvegarder un post.
        
        Args:
            post: Post à sauvegarder
            
        Returns:
            True si sauvegardé, False si doublon
        """
        try:
            doc = post.model_dump(mode='json')
            
            result = self.collection.update_one(
                {'id': post.id},
                {'$set': doc},
                upsert=True
            )
            
            if result.upserted_id:
                self.logger.debug(f"Post inséré: {post.id}")
            else:
                self.logger.debug(f"Post mis à jour: {post.id}")
            
            return True
            
        except Exception as e:
            self.logger.error(f"Erreur sauvegarde: {e}")
            return False
    
    def find_by_id(self, post_id: str) -> Optional[Post]:
        """Trouver un post par ID."""
        doc = self.collection.find_one({'id': post_id})
        if doc:
            doc.pop('_id', None)
            return Post(**doc)
        return None
    
    def find_by_query(self, query: str, limit: int = 100) -> List[Post]:
        """Trouver les posts par requête de recherche."""
        cursor = self.collection.find(
            {'search_query': query}
        ).sort('scraped_at', DESCENDING).limit(limit)
        
        posts = []
        for doc in cursor:
            doc.pop('_id', None)
            posts.append(Post(**doc))
        
        return posts
    
    def find_all(self, limit: int = 100) -> List[Post]:
        """Récupérer tous les posts."""
        cursor = self.collection.find().sort('scraped_at', DESCENDING).limit(limit)
        
        posts = []
        for doc in cursor:
            doc.pop('_id', None)
            posts.append(Post(**doc))
        
        return posts
    
    def count(self, query: Optional[str] = None) -> int:
        """Compter les posts."""
        if query:
            return self.collection.count_documents({'search_query': query})
        return self.collection.count_documents({})
    
    def stats(self) -> dict:
        """Obtenir les statistiques."""
        try:
            total = self.collection.count_documents({})
            
            # Requêtes uniques
            queries = self.collection.distinct('search_query')
            
            return {
                'database': self.db_name,
                'total_posts': total,
                'queries': queries,
                'queries_count': len(queries)
            }
            
        except Exception as e:
            self.logger.error(f"Erreur stats: {e}")
            return {'error': str(e)}
    
    def delete_by_query(self, query: str) -> int:
        """Supprimer les posts d'une requête."""
        result = self.collection.delete_many({'search_query': query})
        self.logger.info(f"Supprimé: {result.deleted_count} posts pour '{query}'")
        return result.deleted_count
    
    def close(self) -> None:
        """Fermer la connexion."""
        if self._client:
            self._client.close()
            self._client = None
            self._db = None
            self._collection = None
            self.logger.info("Connexion MongoDB fermée")
    
    def __enter__(self):
        return self
    
    def __exit__(self, *args):
        self.close()
