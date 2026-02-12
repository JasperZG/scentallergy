export interface Product {
  id: number;
  name: string;
  brand: string;
  year_released: number | null;
  scent_family: string | null;
  concentration_type: string | null;
  gender_target: string | null;
  price_tier: string | null;
  notes_top: string[] | null;
  notes_heart: string[] | null;
  notes_base: string[] | null;
  marketing_description: string | null;
  marketed_region: string | null;
  is_in_production: boolean;
  reformulation_history: unknown | null;
  fragrantica_id: number | null;
  fragrantica_url: string | null;
  basenotes_id: number | null;
  note_count: number | null;
  era: string | null;
  concentration_strength: number | null;
  created_at: string | null;
  updated_at: string | null;
}

export interface ProductListResponse {
  products: Product[];
  total: number;
  skip: number;
  limit: number;
}

export interface ProductSearchParams {
  q?: string;
  brand?: string;
  scent_family?: string;
  year_min?: number;
  year_max?: number;
  skip?: number;
  limit?: number;
}
