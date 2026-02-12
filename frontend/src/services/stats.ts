import { apiFetch } from "./api";
import type {
  StatsOverview,
  AllergenPrevalenceResponse,
  BrandAnalysis,
} from "../types/stats";

export function getStatsOverview(signal?: AbortSignal): Promise<StatsOverview> {
  return apiFetch<StatsOverview>("/stats/overview", { signal });
}

export function getAllergenPrevalence(signal?: AbortSignal): Promise<AllergenPrevalenceResponse> {
  return apiFetch<AllergenPrevalenceResponse>("/stats/allergen-prevalence", { signal });
}

export function getBrandAnalysis(brand: string, signal?: AbortSignal): Promise<BrandAnalysis> {
  return apiFetch<BrandAnalysis>(`/stats/brand-analysis?brand=${encodeURIComponent(brand)}`, { signal });
}
