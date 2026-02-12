import { apiFetch } from "./api";
import type { Allergen, AllergenListResponse } from "../types/allergen";

export async function getAllergens(signal?: AbortSignal): Promise<Allergen[]> {
  const res = await apiFetch<AllergenListResponse>("/allergens/?limit=26", { signal });
  return res.allergens;
}

export function getAllergen(id: number, signal?: AbortSignal): Promise<Allergen> {
  return apiFetch<Allergen>(`/allergens/${id}`, { signal });
}
