"""Fragrantica web scraper."""

import re
from pathlib import Path
from typing import Any, Dict, List, Optional
from urllib.parse import urlencode

from tqdm import tqdm

from src.scraping.base import BaseScraper, ScrapingConfig
from src.scraping.fragrantica.parser import FragranticaParser, FragranticaProduct


class FragranticaScraper(BaseScraper):
    """
    Scraper for Fragrantica fragrance database.

    Collects:
    - Product names and brands
    - Release years
    - Note pyramids (top, heart, base)
    - Main accords
    - Ratings and performance data
    - Descriptions

    Respects rate limiting and implements checkpoint/resume.
    """

    def __init__(
        self,
        config: Optional[ScrapingConfig] = None,
        checkpoint_dir: Optional[Path] = None,
    ):
        super().__init__(config, checkpoint_dir)
        self.parser = FragranticaParser()

    @property
    def name(self) -> str:
        return "fragrantica"

    @property
    def base_url(self) -> str:
        return "https://www.fragrantica.com"

    def scrape(
        self,
        max_products: Optional[int] = None,
        brands: Optional[List[str]] = None,
        resume: bool = True,
    ) -> List[Dict[str, Any]]:
        """
        Scrape products from Fragrantica.

        Args:
            max_products: Maximum number of products to scrape
            brands: Optional list of brands to focus on
            resume: Whether to resume from checkpoint

        Returns:
            List of product dictionaries
        """
        results = []
        scraped_urls = set()

        # Load checkpoint if resuming
        if resume:
            checkpoint = self.load_checkpoint()
            if checkpoint:
                results = checkpoint.get("results", [])
                scraped_urls = set(checkpoint.get("scraped_urls", []))
                print(f"Resuming from checkpoint: {len(results)} products already scraped")

        # Get product URLs to scrape
        if brands:
            product_urls = self._get_brand_products(brands, scraped_urls)
        else:
            product_urls = self._get_all_products(scraped_urls)

        # Apply limit
        if max_products:
            remaining = max_products - len(results)
            product_urls = product_urls[:remaining]

        print(f"Found {len(product_urls)} products to scrape")

        # Scrape each product
        for i, url in enumerate(tqdm(product_urls, desc="Scraping products")):
            if url in scraped_urls:
                continue

            product = self.scrape_product(url)
            if product:
                results.append(product.to_dict())

            scraped_urls.add(url)

            # Save checkpoint periodically
            if (i + 1) % self.config.checkpoint_interval == 0:
                self.save_checkpoint({
                    "results": results,
                    "scraped_urls": list(scraped_urls),
                })

            # Check limit
            if max_products and len(results) >= max_products:
                break

        # Final save
        self.save_checkpoint({
            "results": results,
            "scraped_urls": list(scraped_urls),
            "completed": True,
        })

        return results

    def scrape_product(self, url: str) -> Optional[FragranticaProduct]:
        """Scrape a single product page."""
        full_url = self.build_url(url) if not url.startswith("http") else url

        soup = self.fetch_page(full_url)
        if not soup:
            return None

        return self.parser.parse_product_page(soup, full_url)

    def scrape_brand(self, brand_slug: str) -> List[Dict[str, Any]]:
        """Scrape all products from a specific brand."""
        results = []
        page = 1

        while True:
            url = f"/designers/{brand_slug}.html?page={page}"
            soup = self.fetch_page(self.build_url(url))

            if not soup:
                break

            products = self.parser.parse_search_results(soup)
            if not products:
                break

            for product_info in products:
                product = self.scrape_product(product_info["url"])
                if product:
                    results.append(product.to_dict())

            page += 1

            # Safety limit per brand
            if page > 100:
                break

        return results

    def search_products(
        self,
        query: str,
        max_results: int = 100,
    ) -> List[Dict[str, Any]]:
        """Search for products by query."""
        results = []
        page = 1

        while len(results) < max_results:
            params = {
                "query": query,
                "page": page,
            }
            url = f"/search/?{urlencode(params)}"
            soup = self.fetch_page(self.build_url(url))

            if not soup:
                break

            products = self.parser.parse_search_results(soup)
            if not products:
                break

            for product_info in products:
                if len(results) >= max_results:
                    break

                product = self.scrape_product(product_info["url"])
                if product:
                    results.append(product.to_dict())

            page += 1

        return results

    def _get_brand_products(
        self,
        brands: List[str],
        exclude_urls: set,
    ) -> List[str]:
        """Get product URLs for specific brands."""
        urls = []

        for brand in brands:
            # Convert brand name to URL slug
            slug = brand.lower().replace(" ", "-").replace("'", "")

            page = 1
            while True:
                url = f"/designers/{slug}.html?page={page}"
                soup = self.fetch_page(self.build_url(url))

                if not soup:
                    break

                products = self.parser.parse_search_results(soup)
                if not products:
                    break

                for product in products:
                    if product["url"] not in exclude_urls:
                        urls.append(product["url"])

                page += 1

                # Limit pages per brand
                if page > 50:
                    break

            print(f"Found {len(urls)} products for {brand}")

        return urls

    def _get_all_products(self, exclude_urls: set) -> List[str]:
        """Get product URLs from browse pages."""
        urls = []

        # Scrape from different categories/pages
        categories = [
            "/search/?sSex=female",
            "/search/?sSex=male",
            "/search/?sSex=unisex",
        ]

        for category in categories:
            page = 1
            while True:
                url = f"{category}&page={page}"
                soup = self.fetch_page(self.build_url(url))

                if not soup:
                    break

                products = self.parser.parse_search_results(soup)
                if not products:
                    break

                for product in products:
                    if product["url"] not in exclude_urls:
                        urls.append(product["url"])

                page += 1

                # Limit per category
                if page > 500:
                    break

        return urls

    def get_popular_brands(self, limit: int = 100) -> List[str]:
        """Get list of popular brands."""
        brands = []

        url = "/designers/"
        soup = self.fetch_page(self.build_url(url))

        if not soup:
            return brands

        # Find brand links
        brand_links = soup.find_all("a", href=re.compile(r"/designers/[^/]+\.html"))

        for link in brand_links[:limit]:
            brand_name = link.get_text(strip=True)
            if brand_name and len(brand_name) > 1:
                brands.append(brand_name)

        return brands


def main():
    """Run the Fragrantica scraper."""
    import argparse

    parser = argparse.ArgumentParser(description="Scrape Fragrantica")
    parser.add_argument(
        "--max",
        type=int,
        default=100,
        help="Maximum products to scrape",
    )
    parser.add_argument(
        "--brands",
        nargs="+",
        help="Specific brands to scrape",
    )
    parser.add_argument(
        "--output",
        default="data/raw/fragrantica_products.json",
        help="Output file path",
    )
    parser.add_argument(
        "--no-resume",
        action="store_true",
        help="Don't resume from checkpoint",
    )
    args = parser.parse_args()

    # Configure scraper
    config = ScrapingConfig(
        delay_min=2.0,
        delay_max=5.0,
    )

    scraper = FragranticaScraper(config=config)

    # Clear checkpoint if not resuming
    if args.no_resume:
        scraper.clear_checkpoint()

    # Scrape
    results = scraper.scrape(
        max_products=args.max,
        brands=args.brands,
        resume=not args.no_resume,
    )

    # Save results
    output_path = Path(args.output)
    scraper.save_results(results, output_path.name, output_path.parent)

    print(f"\nScraped {len(results)} products")


if __name__ == "__main__":
    main()
