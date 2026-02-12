import { apiFetch } from "./api";
import type { PredictionResponse } from "../types/prediction";

export function getProductPredictions(
  productId: number,
  signal?: AbortSignal,
): Promise<PredictionResponse> {
  return apiFetch<PredictionResponse>(`/predictions/product/${productId}`, { signal });
}
