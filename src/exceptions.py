"""Exceptions personnalisées."""


class ScraperException(Exception):
    """Exception de base pour le scraper."""
    pass


class LoginError(ScraperException):
    """Erreur de connexion Facebook."""
    
    def __str__(self):
        return f"[LOGIN_ERROR] {super().__str__()}"


class ScrapingError(ScraperException):
    """Erreur pendant le scraping."""
    
    def __str__(self):
        return f"[SCRAPING_ERROR] {super().__str__()}"


class DatabaseError(ScraperException):
    """Erreur de base de données."""
    
    def __str__(self):
        return f"[DATABASE_ERROR] {super().__str__()}"


class ConfigurationError(ScraperException):
    """Erreur de configuration."""
    
    def __str__(self):
        return f"[CONFIG_ERROR] {super().__str__()}"
