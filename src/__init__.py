"""Facebook Scraper - Source module."""

from src.models import Post, Comment, ScrapingResult
from src.scraper import FacebookScraper
from src.repository import MongoRepository
from src.service import FacebookCollector, CollectionStats
from src.logger import LoggerMixin, setup_logger, get_logger
from src.exceptions import (
    ScraperException,
    LoginError,
    ScrapingError,
    DatabaseError,
    ConfigurationError,
)

__all__ = [
    # Models
    'Post',
    'Comment',
    'ScrapingResult',
    # Core
    'FacebookScraper',
    'MongoRepository',
    'FacebookCollector',
    'CollectionStats',
    # Logger
    'LoggerMixin',
    'setup_logger',
    'get_logger',
    # Exceptions
    'ScraperException',
    'LoginError',
    'ScrapingError',
    'DatabaseError',
    'ConfigurationError',
]
