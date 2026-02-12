export interface AllergenPrediction {
  allergen_id: number;
  allergen_name: string;
  cas_number: string | null;
  probability: number;
  predicted_present: boolean;
  confidence_level: "high" | "medium" | "low";
  concentration_min: number | null;
  concentration_max: number | null;
  evidence: PredictionEvidence[];
  notes_matched: string[];
}

export interface PredictionEvidence {
  type?: string;
  reasoning?: string;
}

export interface PredictionResponse {
  product_name: string;
  product_brand: string;
  year_released: number | null;
  predictions: AllergenPrediction[];
  high_risk_count: number;
  medium_risk_count: number;
  model_version: string;
  prediction_method: string;
  warnings: string[];
}
