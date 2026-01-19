"""Système de logging."""

import logging
import sys
from pathlib import Path
from typing import Optional


class LoggerMixin:
    """Mixin pour ajouter un logger à une classe."""
    
    @property
    def logger(self) -> logging.Logger:
        """Obtenir le logger de la classe."""
        if not hasattr(self, '_logger'):
            self._logger = logging.getLogger(self.__class__.__name__)
        return self._logger


def setup_logger(
    name: str = "facebook_scraper",
    level: str = "INFO",
    log_file: Optional[str] = None
) -> logging.Logger:
    """
    Configurer le logger principal.
    
    Args:
        name: Nom du logger
        level: Niveau de log (DEBUG, INFO, WARNING, ERROR)
        log_file: Fichier de log (optionnel)
        
    Returns:
        Logger configuré
    """
    logger = logging.getLogger(name)
    logger.setLevel(getattr(logging, level.upper()))
    
    
    formatter = logging.Formatter(
        '%(asctime)s | %(levelname)s | %(name)s | %(message)s',
        datefmt='%Y-%m-%d %H:%M:%S'
    )
    
    console_handler = logging.StreamHandler(sys.stdout)
    console_handler.setFormatter(formatter)
    logger.addHandler(console_handler)
    
    if log_file:
        log_path = Path(log_file)
        log_path.parent.mkdir(parents=True, exist_ok=True)
        
        file_handler = logging.FileHandler(log_file, encoding='utf-8')
        file_handler.setFormatter(formatter)
        logger.addHandler(file_handler)
    
    return logger


_default_logger: Optional[logging.Logger] = None


def get_logger() -> logging.Logger:
    """Obtenir le logger par défaut."""
    global _default_logger
    if _default_logger is None:
        _default_logger = setup_logger()
    return _default_logger
