

import os
from dataclasses import dataclass, field
from typing import Optional


@dataclass(frozen=True)
class FacebookConfig:
    """Configuration des identifiants Facebook."""
    
    email: str = field(default_factory=lambda: os.getenv("FACEBOOK_EMAIL", ""))
    password: str = field(default_factory=lambda: os.getenv("FACEBOOK_PASSWORD", ""))
    
    def is_configured(self) -> bool:
        """Vérifier si les identifiants sont configurés."""
        return bool(self.email and self.password)


@dataclass(frozen=True)
class MongoDBConfig:
    """Configuration MongoDB."""
    
    host: str = field(default_factory=lambda: os.getenv("MONGO_HOST", "localhost"))
    port: int = field(default_factory=lambda: int(os.getenv("MONGO_PORT", "27017")))
    database: str = field(default_factory=lambda: os.getenv("MONGO_DATABASE", "facebook_scraper"))
    
    @property
    def uri(self) -> str:
        """URI de connexion MongoDB."""
        return f"mongodb://{self.host}:{self.port}/{self.database}"


@dataclass(frozen=True)
class ScraperConfig:
    """Configuration du scraper."""
    
    headless: bool = field(default_factory=lambda: os.getenv("HEADLESS", "false").lower() == "true")
    max_posts: int = field(default_factory=lambda: int(os.getenv("MAX_POSTS", "50")))
    max_comments: int = field(default_factory=lambda: int(os.getenv("MAX_COMMENTS", "10")))
    download_images: bool = field(default_factory=lambda: os.getenv("DOWNLOAD_IMAGES", "true").lower() == "true")
    images_folder: str = field(default_factory=lambda: os.getenv("IMAGES_FOLDER", "images"))


@dataclass(frozen=True)
class AirflowConfig:
    """Configuration Airflow."""
    
    url: str = field(default_factory=lambda: os.getenv("AIRFLOW_URL", "http://localhost:8080"))
    username: str = field(default_factory=lambda: os.getenv("AIRFLOW_USER", "admin"))
    password: str = field(default_factory=lambda: os.getenv("AIRFLOW_PASSWORD", "admin"))


@dataclass(frozen=True)
class LoggingConfig:
    """Configuration du logging."""
    
    level: str = field(default_factory=lambda: os.getenv("LOG_LEVEL", "INFO"))
    file: str = field(default_factory=lambda: os.getenv("LOG_FILE", "logs/scraper.log"))


@dataclass
class AppConfig:
    """Configuration principale de l'application."""
    
    facebook: FacebookConfig = field(default_factory=FacebookConfig)
    mongodb: MongoDBConfig = field(default_factory=MongoDBConfig)
    scraper: ScraperConfig = field(default_factory=ScraperConfig)
    airflow: AirflowConfig = field(default_factory=AirflowConfig)
    logging: LoggingConfig = field(default_factory=LoggingConfig)


_config: Optional[AppConfig] = None


def get_config() -> AppConfig:
    """Obtenir la configuration (singleton)."""
    global _config
    if _config is None:
        try:
            from dotenv import load_dotenv
            load_dotenv()
        except ImportError:
            pass
        _config = AppConfig()
    return _config


def reload_config() -> AppConfig:
    """Recharger la configuration."""
    global _config
    try:
        from dotenv import load_dotenv
        load_dotenv(override=True)
    except ImportError:
        pass
    _config = AppConfig()
    return _config
