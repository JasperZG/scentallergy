export interface Allergen {
  id: number;
  common_name: string;
  inci_name: string;
  cas_number: string | null;
  molecular_formula: string | null;
  molecular_weight: number | null;
  smiles: string | null;
  scent_profile: string[] | null;
  natural_sources: string[] | null;
  typical_concentration_min: number | null;
  typical_concentration_max: number | null;
  sensitization_rate: number | null;
  eu_disclosure_threshold: number | null;
  ifra_restriction_status: string | null;
  ifra_restriction_date: string | null;
  pubchem_cid: number | null;
  created_at: string | null;
  updated_at: string | null;
}

export interface AllergenListResponse {
  allergens: Allergen[];
  total: number;
  skip: number;
  limit: number;
}
