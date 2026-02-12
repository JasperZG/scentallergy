export interface StatsOverview {
  total_products: number;
  total_allergens: number;
  verified_disclosures: number;
  products_by_scent_family: Record<string, number>;
  products_by_decade: Record<string, number>;
}

export interface AllergenPrevalenceResponse {
  year_range: { start: number; end: number };
  prevalence_by_allergen: Record<string, Record<string, number>>;
  products_by_year: Record<string, number>;
}

export interface BrandAnalysis {
  brand: string;
  product_count: number;
  most_common_allergens: { allergen: string; count: number }[];
  products_by_decade: Record<string, number>;
  scent_families: string[];
  message?: string;
}
