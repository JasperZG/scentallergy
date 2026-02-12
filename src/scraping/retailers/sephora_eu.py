"""Sephora EU scraper for ground truth allergen data."""

import re
from pathlib import Path
from typing import Any, Dict, List, Optional

from bs4 import BeautifulSoup
from tqdm import tqdm

from src.scraping.base import BaseScraper, ScrapingConfig, TextNormalizer
from src.scraping.retailers.allergen_parser import AllergenParser


class SephoraEUScraper(BaseScraper):
    """
    Scraper for Sephora EU sites (France, Germany, Italy, Spain).

    EU products must legally disclose the 26 fragrance allergens
    when present above threshold concentrations.

    This provides ground truth data for supervised learning.
    """

    COUNTRY_URLS = {
        "fr": "https://www.sephora.fr",
        "de": "https://www.sephora.de",
        "it": "https://www.sephora.it",
        "es": "https://www.sephora.es",
    }

    def __init__(
        self,
        country: str = "fr",
        config: Optional[ScrapingConfig] = None,
        checkpoint_dir: Optional[Path] = None,
    ):
        super().__init__(config, checkpoint_dir)
        self.country = country
        self._base_url = self.COUNTRY_URLS.get(country, self.COUNTRY_URLS["fr"])
        self.allergen_parser = AllergenParser()
        self.normalizer = TextNormalizer()

    @property
    def name(self) -> str:
        return f"sephora_{self.country}"

    @property
    def base_url(self) -> str:
        return self._base_url

    def scrape(
        self,
        max_products: Optional[int] = None,
        category: str = "parfum",
        resume: bool = True,
    ) -> List[Dict[str, Any]]:
        """
        Scrape fragrance products with ingredient/allergen data.

        Args:
            max_products: Maximum products to scrape
            category: Product category to scrape
            resume: Whether to resume from checkpoint

        Returns:
            List of products with disclosed allergens
        """
        results = []
        scraped_urls = set()

        # Load checkpoint if resuming
        if resume:
            checkpoint = self.load_checkpoint()
            if checkpoint:
                results = checkpoint.get("results", [])
                scraped_urls = set(checkpoint.get("scraped_urls", []))
                print(f"Resuming: {len(results)} products already scraped")

        # Get product URLs
        product_urls = self._get_category_products(category, scraped_urls)

        if max_products:
            remaining = max_products - len(results)
            product_urls = product_urls[:remaining]

        print(f"Found {len(product_urls)} products to scrape")

        # Scrape each product
        for i, url in enumerate(tqdm(product_urls, desc="Scraping products")):
            if url in scraped_urls:
                continue

            product = self._scrape_product(url)
            if product and product.get("disclosed_allergens"):
                results.append(product)

            scraped_urls.add(url)

            # Checkpoint
            if (i + 1) % self.config.checkpoint_interval == 0:
                self.save_checkpoint({
                    "results": results,
                    "scraped_urls": list(scraped_urls),
                })

        # Final save
        self.save_checkpoint({
            "results": results,
            "scraped_urls": list(scraped_urls),
            "completed": True,
        })

        return results

    def _scrape_product(self, url: str) -> Optional[Dict[str, Any]]:
        """Scrape a single product page."""
        full_url = self.build_url(url) if not url.startswith("http") else url

        soup = self.fetch_page(full_url)
        if not soup:
            return None

        try:
            product = {
                "source": "sephora",
                "source_country": self.country,
                "source_url": full_url,
            }

            # Extract product info
            product["name"] = self._extract_name(soup)
            product["brand"] = self._extract_brand(soup)

            if not product["name"] or not product["brand"]:
                return None

            # Extract ingredients
            ingredients = self._extract_ingredients(soup)
            product["ingredients_raw"] = ingredients

            # Parse allergens from ingredients
            if ingredients:
                allergens = self.allergen_parser.parse_ingredient_list(ingredients)
                product["disclosed_allergens"] = [
                    {
                        "name": a.allergen_name,
                        "inci": a.inci_name,
                        "matched_text": a.matched_text,
                    }
                    for a in allergens
                ]
            else:
                product["disclosed_allergens"] = []

            # Extract additional metadata
            product["price"] = self._extract_price(soup)
            product["size"] = self._extract_size(soup)
            product["concentration_type"] = self._extract_concentration(product["name"])

            return product

        except Exception as e:
            print(f"Error parsing product: {e}")
            return None

    def _get_category_products(
        self,
        category: str,
        exclude_urls: set,
    ) -> List[str]:
        """Get product URLs from category pages."""
        urls = []
        page = 1

        # Category URL mapping
        category_paths = {
            "parfum": "/parfum/",
            "parfum-femme": "/parfum/parfum-femme/",
            "parfum-homme": "/parfum/parfum-homme/",
        }

        base_path = category_paths.get(category, f"/{category}/")

        while True:
            url = f"{base_path}?page={page}"
            soup = self.fetch_page(self.build_url(url))

            if not soup:
                break

            # Find product links
            product_links = self._find_product_links(soup)

            if not product_links:
                break

            for link in product_links:
                if link not in exclude_urls:
                    urls.append(link)

            page += 1

            # Safety limit
            if page > 100:
                break

        return urls

    def _find_product_links(self, soup: BeautifulSoup) -> List[str]:
        """Find product links on a category page."""
        links = []

        # Look for product cards
        product_cards = soup.find_all("a", href=re.compile(r"/p/[^/]+"))

        for card in product_cards:
            href = card.get("href", "")
            if href and "/p/" in href:
                links.append(href)

        return list(set(links))  # Deduplicate

    def _extract_name(self, soup: BeautifulSoup) -> Optional[str]:
        """Extract product name."""
        # Try various selectors
        selectors = [
            ("h1", {"class": "product-name"}),
            ("span", {"itemprop": "name"}),
            ("h1", {}),
        ]

        for tag, attrs in selectors:
            element = soup.find(tag, attrs)
            if element:
                return element.get_text(strip=True)

        return None

    def _extract_brand(self, soup: BeautifulSoup) -> Optional[str]:
        """Extract brand name."""
        selectors = [
            ("a", {"class": "brand-name"}),
            ("span", {"itemprop": "brand"}),
            ("a", {"class": re.compile(r"brand")}),
        ]

        for tag, attrs in selectors:
            element = soup.find(tag, attrs)
            if element:
                return self.normalizer.normalize_brand(element.get_text(strip=True))

        return None

    def _extract_ingredients(self, soup: BeautifulSoup) -> Optional[str]:
        """Extract ingredient list."""
        # Look for ingredients section
        selectors = [
            ("div", {"id": "ingredients"}),
            ("div", {"class": re.compile(r"ingredient")}),
            ("section", {"id": "ingredients"}),
        ]

        for tag, attrs in selectors:
            element = soup.find(tag, attrs)
            if element:
                return element.get_text(separator=" ", strip=True)

        # Try to find in tabs
        tabs = soup.find_all("div", class_=re.compile(r"tab-content|accordion"))
        for tab in tabs:
            text = tab.get_text().lower()
            if "ingredient" in text or "composition" in text:
                return tab.get_text(separator=" ", strip=True)

        return None

    def _extract_price(self, soup: BeautifulSoup) -> Optional[float]:
        """Extract product price."""
        price_elem = soup.find("span", class_=re.compile(r"price"))
        if price_elem:
            price_text = price_elem.get_text(strip=True)
            # Extract numeric value
            match = re.search(r"[\d,]+[.,]\d{2}", price_text)
            if match:
                price_str = match.group().replace(",", ".")
                try:
                    return float(price_str)
                except ValueError:
                    pass
        return None

    def _extract_size(self, soup: BeautifulSoup) -> Optional[str]:
        """Extract product size/volume."""
        # Look for size in product name or description
        size_pattern = r"(\d+(?:\.\d+)?\s*(?:ml|ML|oz|OZ))"

        for text in [str(soup)]:
            match = re.search(size_pattern, text)
            if match:
                return match.group(1)

        return None

    def _extract_concentration(self, name: str) -> Optional[str]:
        """Extract concentration type from product name."""
        name_lower = name.lower()

        if "parfum" in name_lower and "eau" not in name_lower:
            return "Parfum"
        elif "eau de parfum" in name_lower or "edp" in name_lower:
            return "Eau de Parfum"
        elif "eau de toilette" in name_lower or "edt" in name_lower:
            return "Eau de Toilette"
        elif "eau de cologne" in name_lower or "cologne" in name_lower:
            return "Eau de Cologne"

        return None


class DouglasEUScraper(BaseScraper):
    """
    Scraper for Douglas EU stores.

    Similar structure to Sephora - extracts products with
    disclosed allergen information.
    """

    COUNTRY_URLS = {
        "de": "https://www.douglas.de",
        "fr": "https://www.douglas.fr",
        "it": "https://www.douglas.it",
        "at": "https://www.douglas.at",
    }

    def __init__(
        self,
        country: str = "de",
        config: Optional[ScrapingConfig] = None,
        checkpoint_dir: Optional[Path] = None,
    ):
        super().__init__(config, checkpoint_dir)
        self.country = country
        self._base_url = self.COUNTRY_URLS.get(country, self.COUNTRY_URLS["de"])
        self.allergen_parser = AllergenParser()

    @property
    def name(self) -> str:
        return f"douglas_{self.country}"

    @property
    def base_url(self) -> str:
        return self._base_url

    def scrape(self, **kwargs) -> List[Dict[str, Any]]:
        """Scrape Douglas products."""
        # Similar implementation to Sephora
        # Placeholder - implement based on Douglas site structure
        return []


def main():
    """Run EU retailer scrapers."""
    import argparse

    parser = argparse.ArgumentParser(description="Scrape EU retailers for allergen data")
    parser.add_argument(
        "--site",
        choices=["sephora", "douglas"],
        default="sephora",
    )
    parser.add_argument(
        "--country",
        default="fr",
    )
    parser.add_argument(
        "--max",
        type=int,
        default=50,
    )
    parser.add_argument(
        "--output",
        default="data/raw/eu_allergen_disclosures.json",
    )
    args = parser.parse_args()

    config = ScrapingConfig(
        delay_min=3.0,
        delay_max=7.0,
    )

    if args.site == "sephora":
        scraper = SephoraEUScraper(country=args.country, config=config)
    else:
        scraper = DouglasEUScraper(country=args.country, config=config)

    results = scraper.scrape(max_products=args.max)

    output_path = Path(args.output)
    scraper.save_results(results, output_path.name, output_path.parent)

    # Print summary
    total_allergens = sum(len(p.get("disclosed_allergens", [])) for p in results)
    print(f"\nScraped {len(results)} products with {total_allergens} total allergen disclosures")


if __name__ == "__main__":
    main()
