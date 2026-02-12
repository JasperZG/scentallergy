"""Web scraping modules for data collection."""

from src.scraping.base import BaseScraper, ScrapingConfig
from src.scraping.fragrantica.scraper import FragranticaScraper
from src.scraping.pubchem.client import PubChemClient

__all__ = [
    "BaseScraper",
    "ScrapingConfig",
    "FragranticaScraper",
    "PubChemClient",
]
