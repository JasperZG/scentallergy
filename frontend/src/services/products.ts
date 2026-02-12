import { apiFetch } from "./api";
import type { Product, ProductListResponse, ProductSearchParams } from "../types/product";

export function searchProducts(
  params: ProductSearchParams,
  signal?: AbortSignal,
): Promise<ProductListResponse> {
  const query = new URLSearchParams();
  if (params.q) query.set("q", params.q);
  if (params.brand) query.set("brand", params.brand);
  if (params.scent_family) query.set("scent_family", params.scent_family);
  if (params.year_min) query.set("year_min", String(params.year_min));
  if (params.year_max) query.set("year_max", String(params.year_max));
  if (params.skip) query.set("skip", String(params.skip));
  if (params.limit) query.set("limit", String(params.limit));

  // Use /products/search when there's a text query, /products/ for filter-only
  const path = params.q ? `/products/search?${query}` : `/products/?${query}`;
  return apiFetch<ProductListResponse>(path, { signal });
}

export function getProduct(id: number, signal?: AbortSignal): Promise<Product> {
  return apiFetch<Product>(`/products/${id}`, { signal });
}
