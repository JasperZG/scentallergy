"""Parser for Fragrantica product pages."""

import re
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional

from bs4 import BeautifulSoup, Tag

from src.scraping.base import TextNormalizer


@dataclass
class FragranticaProduct:
    """Parsed product data from Fragrantica."""

    name: str
    brand: str
    fragrantica_id: Optional[int] = None
    fragrantica_url: Optional[str] = None
    year_released: Optional[int] = None
    gender_target: Optional[str] = None
    scent_family: Optional[str] = None
    concentration_type: Optional[str] = None
    notes_top: List[str] = field(default_factory=list)
    notes_heart: List[str] = field(default_factory=list)
    notes_base: List[str] = field(default_factory=list)
    main_accords: List[str] = field(default_factory=list)
    rating: Optional[float] = None
    rating_count: Optional[int] = None
    longevity: Optional[str] = None
    sillage: Optional[str] = None
    description: Optional[str] = None
    perfumer: Optional[str] = None
    is_discontinued: bool = False

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for database insertion."""
        return {
            "name": self.name,
            "brand": self.brand,
            "fragrantica_id": self.fragrantica_id,
            "fragrantica_url": self.fragrantica_url,
            "year_released": self.year_released,
            "gender_target": self.gender_target,
            "scent_family": self.scent_family,
            "concentration_type": self.concentration_type,
            "notes_top": self.notes_top,
            "notes_heart": self.notes_heart,
            "notes_base": self.notes_base,
            "marketing_description": self.description,
            "is_in_production": not self.is_discontinued,
            "source_urls": [self.fragrantica_url] if self.fragrantica_url else [],
        }


class FragranticaParser:
    """
    Parser for Fragrantica product pages.

    Extracts:
    - Product name and brand
    - Release year
    - Gender target
    - Note pyramid (top, heart, base)
    - Main accords
    - Ratings and performance data
    - Description
    """

    def __init__(self):
        self.normalizer = TextNormalizer()

    def parse_product_page(self, soup: BeautifulSoup, url: str) -> Optional[FragranticaProduct]:
        """Parse a Fragrantica product page."""
        try:
            # Extract product name and brand
            name, brand = self._extract_name_brand(soup)
            if not name or not brand:
                return None

            product = FragranticaProduct(
                name=name,
                brand=brand,
                fragrantica_url=url,
            )

            # Extract Fragrantica ID from URL
            product.fragrantica_id = self._extract_id_from_url(url)

            # Extract year
            product.year_released = self._extract_year(soup)

            # Extract gender
            product.gender_target = self._extract_gender(soup)

            # Extract concentration type
            product.concentration_type = self._extract_concentration(soup, name)

            # Extract notes
            notes = self._extract_notes(soup)
            product.notes_top = notes.get("top", [])
            product.notes_heart = notes.get("heart", [])
            product.notes_base = notes.get("base", [])

            # Extract main accords
            product.main_accords = self._extract_accords(soup)

            # Extract rating
            product.rating, product.rating_count = self._extract_rating(soup)

            # Extract description
            product.description = self._extract_description(soup)

            # Extract perfumer
            product.perfumer = self._extract_perfumer(soup)

            # Check if discontinued
            product.is_discontinued = self._check_discontinued(soup)

            return product

        except Exception as e:
            print(f"Error parsing product page: {e}")
            return None

    def _extract_name_brand(self, soup: BeautifulSoup) -> tuple[Optional[str], Optional[str]]:
        """Extract product name and brand."""
        # Try to find the main heading
        h1 = soup.find("h1")
        if not h1:
            return None, None

        # The structure is usually: Brand Name for Gender
        text = h1.get_text(strip=True)

        # Try to find brand link
        brand_link = soup.find("span", itemprop="name")
        if brand_link:
            brand = brand_link.get_text(strip=True)
            # Remove brand from name
            name = text.replace(brand, "").strip()
            # Clean up common suffixes
            for suffix in [" for Women", " for Men", " for Women and Men"]:
                name = name.replace(suffix, "")
            return name.strip(), self.normalizer.normalize_brand(brand)

        return None, None

    def _extract_id_from_url(self, url: str) -> Optional[int]:
        """Extract Fragrantica ID from URL."""
        # URL format: /perfume/Brand/Name-ID.html
        match = re.search(r"-(\d+)\.html", url)
        if match:
            return int(match.group(1))
        return None

    def _extract_year(self, soup: BeautifulSoup) -> Optional[int]:
        """Extract release year."""
        # Look for year in various places
        info_divs = soup.find_all("div", class_="cell small-6")
        for div in info_divs:
            text = div.get_text()
            year = self.normalizer.extract_year(text)
            if year:
                return year

        # Try the description area
        desc = soup.find("div", itemprop="description")
        if desc:
            year = self.normalizer.extract_year(desc.get_text())
            if year:
                return year

        return None

    def _extract_gender(self, soup: BeautifulSoup) -> Optional[str]:
        """Extract target gender."""
        h1 = soup.find("h1")
        if h1:
            text = h1.get_text().lower()
            if "for women and men" in text or "unisex" in text:
                return "unisex"
            elif "for women" in text:
                return "feminine"
            elif "for men" in text:
                return "masculine"

        return None

    def _extract_concentration(self, soup: BeautifulSoup, name: str) -> Optional[str]:
        """Extract concentration type from name or page."""
        name_lower = name.lower()

        concentration_map = {
            "parfum": "Parfum",
            "extrait": "Parfum",
            "eau de parfum": "Eau de Parfum",
            "edp": "Eau de Parfum",
            "eau de toilette": "Eau de Toilette",
            "edt": "Eau de Toilette",
            "eau de cologne": "Eau de Cologne",
            "edc": "Eau de Cologne",
            "cologne": "Eau de Cologne",
            "eau fraiche": "Eau Fraiche",
        }

        for key, value in concentration_map.items():
            if key in name_lower:
                return value

        return None

    def _extract_notes(self, soup: BeautifulSoup) -> Dict[str, List[str]]:
        """Extract note pyramid."""
        notes = {"top": [], "heart": [], "base": []}

        # Find the pyramid section
        pyramid = soup.find("div", id="pyramid")
        if not pyramid:
            # Try alternative structure
            pyramid = soup.find("div", class_="notes-box")

        if not pyramid:
            return notes

        # Look for note sections
        sections = pyramid.find_all("div", class_=re.compile(r"accord|notes"))

        for section in sections:
            # Determine which tier
            header = section.find(["h4", "b", "span"])
            if not header:
                continue

            header_text = header.get_text().lower()

            if "top" in header_text:
                tier = "top"
            elif "heart" in header_text or "middle" in header_text:
                tier = "heart"
            elif "base" in header_text or "bottom" in header_text:
                tier = "base"
            else:
                continue

            # Extract note names
            note_links = section.find_all("a")
            for link in note_links:
                note_name = link.get_text(strip=True)
                if note_name and len(note_name) > 1:
                    notes[tier].append(self.normalizer.normalize_note(note_name))

        return notes

    def _extract_accords(self, soup: BeautifulSoup) -> List[str]:
        """Extract main accords."""
        accords = []

        # Look for accord bars
        accord_div = soup.find("div", class_="accord-bar")
        if accord_div:
            parent = accord_div.parent
            if parent:
                for accord in parent.find_all("div", class_="accord-bar"):
                    name_span = accord.find("span")
                    if name_span:
                        accords.append(name_span.get_text(strip=True).lower())

        return accords[:10]  # Limit to top 10 accords

    def _extract_rating(self, soup: BeautifulSoup) -> tuple[Optional[float], Optional[int]]:
        """Extract rating and vote count."""
        # Look for rating element
        rating_span = soup.find("span", itemprop="ratingValue")
        if rating_span:
            try:
                rating = float(rating_span.get_text(strip=True))
            except ValueError:
                rating = None
        else:
            rating = None

        # Look for vote count
        count_span = soup.find("span", itemprop="ratingCount")
        if count_span:
            try:
                count_text = count_span.get_text(strip=True)
                count = int(re.sub(r"[,\s]", "", count_text))
            except ValueError:
                count = None
        else:
            count = None

        return rating, count

    def _extract_description(self, soup: BeautifulSoup) -> Optional[str]:
        """Extract product description."""
        desc_div = soup.find("div", itemprop="description")
        if desc_div:
            # Get text, remove excessive whitespace
            text = desc_div.get_text(separator=" ", strip=True)
            # Limit length
            if len(text) > 2000:
                text = text[:2000] + "..."
            return text

        return None

    def _extract_perfumer(self, soup: BeautifulSoup) -> Optional[str]:
        """Extract perfumer/nose name."""
        # Look for perfumer link
        perfumer_link = soup.find("a", href=re.compile(r"/noses/"))
        if perfumer_link:
            return perfumer_link.get_text(strip=True)

        return None

    def _check_discontinued(self, soup: BeautifulSoup) -> bool:
        """Check if product is discontinued."""
        # Look for discontinued indicator
        page_text = soup.get_text().lower()
        return "discontinued" in page_text or "was launched" in page_text

    def parse_search_results(self, soup: BeautifulSoup) -> List[Dict[str, str]]:
        """Parse search results page to get product URLs."""
        products = []

        # Find all product links
        product_divs = soup.find_all("div", class_="cell card fr-news-box")

        for div in product_divs:
            link = div.find("a", href=re.compile(r"/perfume/"))
            if link:
                href = link.get("href", "")
                name = link.get_text(strip=True)
                products.append({
                    "url": href,
                    "name": name,
                })

        return products
