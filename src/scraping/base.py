"""Base scraper class with common functionality."""

import json
import random
import time
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional
from urllib.parse import urljoin

import requests
from bs4 import BeautifulSoup

from src.config import settings


@dataclass
class ScrapingConfig:
    """Configuration for web scraping."""

    delay_min: float = 2.0
    delay_max: float = 5.0
    max_retries: int = 3
    retry_delay: float = 10.0
    timeout: int = 30
    user_agent: str = settings.user_agent
    respect_robots_txt: bool = True
    checkpoint_interval: int = 100  # Save checkpoint every N items


@dataclass
class ScrapeResult:
    """Result of a scraping operation."""

    success: bool
    data: Optional[Dict[str, Any]] = None
    error: Optional[str] = None
    url: Optional[str] = None
    timestamp: datetime = field(default_factory=datetime.utcnow)


class BaseScraper(ABC):
    """
    Base class for all web scrapers.

    Implements common functionality:
    - Rate limiting with random delays
    - Retry logic with exponential backoff
    - Checkpoint/resume capability
    - Respectful scraping practices
    """

    def __init__(
        self,
        config: Optional[ScrapingConfig] = None,
        checkpoint_dir: Optional[Path] = None,
    ):
        self.config = config or ScrapingConfig()
        self.checkpoint_dir = checkpoint_dir or Path("data/checkpoints")
        self.checkpoint_dir.mkdir(parents=True, exist_ok=True)

        self.session = requests.Session()
        self.session.headers.update({
            "User-Agent": self.config.user_agent,
            "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
            "Accept-Language": "en-US,en;q=0.5",
            "Accept-Encoding": "gzip, deflate",
            "Connection": "keep-alive",
        })

        self._request_count = 0
        self._last_request_time = 0.0

    @property
    @abstractmethod
    def name(self) -> str:
        """Scraper name for logging and checkpoints."""
        pass

    @property
    @abstractmethod
    def base_url(self) -> str:
        """Base URL for the target site."""
        pass

    def _rate_limit(self) -> None:
        """Apply rate limiting between requests."""
        elapsed = time.time() - self._last_request_time
        delay = random.uniform(self.config.delay_min, self.config.delay_max)

        if elapsed < delay:
            sleep_time = delay - elapsed
            time.sleep(sleep_time)

        self._last_request_time = time.time()

    def _make_request(
        self,
        url: str,
        method: str = "GET",
        **kwargs,
    ) -> Optional[requests.Response]:
        """
        Make an HTTP request with rate limiting and retry logic.
        """
        self._rate_limit()

        for attempt in range(self.config.max_retries):
            try:
                self._request_count += 1

                response = self.session.request(
                    method,
                    url,
                    timeout=self.config.timeout,
                    **kwargs,
                )

                # Check for rate limiting responses
                if response.status_code == 429:
                    retry_after = int(response.headers.get("Retry-After", 60))
                    print(f"Rate limited. Waiting {retry_after}s...")
                    time.sleep(retry_after)
                    continue

                # Check for server errors
                if response.status_code >= 500:
                    print(f"Server error {response.status_code}. Retrying...")
                    time.sleep(self.config.retry_delay * (attempt + 1))
                    continue

                response.raise_for_status()
                return response

            except requests.exceptions.Timeout:
                print(f"Timeout on attempt {attempt + 1}/{self.config.max_retries}")
                time.sleep(self.config.retry_delay)

            except requests.exceptions.RequestException as e:
                print(f"Request error: {e}")
                if attempt < self.config.max_retries - 1:
                    time.sleep(self.config.retry_delay * (attempt + 1))

        return None

    def fetch_page(self, url: str) -> Optional[BeautifulSoup]:
        """Fetch a page and return parsed BeautifulSoup object."""
        response = self._make_request(url)

        if response is None:
            return None

        return BeautifulSoup(response.text, "lxml")

    def fetch_json(self, url: str, **kwargs) -> Optional[Dict[str, Any]]:
        """Fetch JSON data from a URL."""
        response = self._make_request(url, **kwargs)

        if response is None:
            return None

        try:
            return response.json()
        except json.JSONDecodeError:
            print(f"Failed to parse JSON from {url}")
            return None

    def build_url(self, path: str) -> str:
        """Build full URL from path."""
        return urljoin(self.base_url, path)

    # Checkpoint management

    @property
    def checkpoint_file(self) -> Path:
        """Path to checkpoint file for this scraper."""
        return self.checkpoint_dir / f"{self.name}_checkpoint.json"

    def save_checkpoint(self, data: Dict[str, Any]) -> None:
        """Save scraping progress to checkpoint file."""
        checkpoint = {
            "scraper": self.name,
            "timestamp": datetime.utcnow().isoformat(),
            "request_count": self._request_count,
            **data,
        }

        with open(self.checkpoint_file, "w") as f:
            json.dump(checkpoint, f, indent=2, default=str)

        print(f"Checkpoint saved: {self._request_count} requests made")

    def load_checkpoint(self) -> Optional[Dict[str, Any]]:
        """Load checkpoint if it exists."""
        if not self.checkpoint_file.exists():
            return None

        try:
            with open(self.checkpoint_file) as f:
                return json.load(f)
        except json.JSONDecodeError:
            print("Failed to load checkpoint, starting fresh")
            return None

    def clear_checkpoint(self) -> None:
        """Clear the checkpoint file."""
        if self.checkpoint_file.exists():
            self.checkpoint_file.unlink()

    # Data storage

    def save_results(
        self,
        results: List[Dict[str, Any]],
        filename: str,
        output_dir: Optional[Path] = None,
    ) -> Path:
        """Save scraped results to JSON file."""
        output_dir = output_dir or Path("data/raw")
        output_dir.mkdir(parents=True, exist_ok=True)

        output_path = output_dir / filename

        with open(output_path, "w", encoding="utf-8") as f:
            json.dump(results, f, indent=2, ensure_ascii=False, default=str)

        print(f"Saved {len(results)} results to {output_path}")
        return output_path

    @abstractmethod
    def scrape(self, **kwargs) -> List[Dict[str, Any]]:
        """Main scraping method. Must be implemented by subclasses."""
        pass


class TextNormalizer:
    """Utility class for normalizing scraped text."""

    @staticmethod
    def normalize_note(note: str) -> str:
        """Normalize a fragrance note name."""
        # Lowercase and strip
        note = note.lower().strip()

        # Remove common prefixes/suffixes
        prefixes = ["accord", "absolute", "essential oil", "oil"]
        for prefix in prefixes:
            if note.endswith(f" {prefix}"):
                note = note[: -len(prefix) - 1]

        # Common replacements
        replacements = {
            "bergamotte": "bergamot",
            "citron": "lemon",
            "musc": "musk",
            "bois": "wood",
            "fleur": "flower",
            "ambre": "amber",
            "vanille": "vanilla",
        }

        return replacements.get(note, note)

    @staticmethod
    def normalize_brand(brand: str) -> str:
        """Normalize a brand name."""
        # Uppercase first letter of each word
        brand = brand.strip().title()

        # Common corrections
        corrections = {
            "Chanel": "Chanel",
            "Dior": "Dior",
            "Christian Dior": "Dior",
            "Ysl": "Yves Saint Laurent",
            "Yves Saint Laurent": "Yves Saint Laurent",
            "Givenchy": "Givenchy",
            "Guerlain": "Guerlain",
            "Hermes": "Hermès",
            "Lancome": "Lancôme",
        }

        return corrections.get(brand, brand)

    @staticmethod
    def extract_year(text: str) -> Optional[int]:
        """Extract a year from text."""
        import re

        # Look for 4-digit year
        match = re.search(r"\b(19\d{2}|20[0-2]\d)\b", text)
        if match:
            year = int(match.group(1))
            if 1900 <= year <= 2030:
                return year

        return None
