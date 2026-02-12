import { useState, useEffect } from "react";
import { useSearchParams } from "react-router-dom";
import SearchBar from "../components/ui/SearchBar";
import LoadingSpinner from "../components/ui/LoadingSpinner";
import ProductCard from "../components/product/ProductCard";
import { useFetch } from "../hooks/useFetch";
import { useDebounce } from "../hooks/useDebounce";
import { searchProducts } from "../services/products";

export default function SearchPage() {
  const [searchParams, setSearchParams] = useSearchParams();
  const initialQ = searchParams.get("q") ?? "";
  const initialBrand = searchParams.get("brand") ?? "";

  const [query, setQuery] = useState(initialQ);
  const [brand, setBrand] = useState(initialBrand);

  const debouncedQuery = useDebounce(query, 400);
  const debouncedBrand = useDebounce(brand, 400);

  const { data, loading, error } = useFetch(
    (signal) => searchProducts({ q: debouncedQuery, brand: debouncedBrand, limit: 50 }, signal),
    [debouncedQuery, debouncedBrand],
  );

  // Sync URL params when debounced values change (#10)
  useEffect(() => {
    const params: Record<string, string> = {};
    if (debouncedQuery.trim()) params.q = debouncedQuery.trim();
    if (debouncedBrand.trim()) params.brand = debouncedBrand.trim();
    setSearchParams(params, { replace: true });
  }, [debouncedQuery, debouncedBrand, setSearchParams]);

  function handleSearch() {
    const params: Record<string, string> = {};
    if (query.trim()) params.q = query.trim();
    if (brand.trim()) params.brand = brand.trim();
    setSearchParams(params);
  }

  return (
    <div className="mx-auto max-w-7xl px-4 sm:px-6 lg:px-8 py-8">
      <h1 className="text-2xl font-bold text-gray-900 mb-6">Search Products</h1>

      <div className="flex flex-col sm:flex-row gap-3 mb-6">
        <div className="flex-1">
          <SearchBar value={query} onChange={setQuery} onSubmit={handleSearch} placeholder="Perfume name..." />
        </div>
        <div className="sm:w-48">
          <input
            type="text"
            value={brand}
            onChange={(e) => setBrand(e.target.value)}
            placeholder="Brand filter..."
            className="w-full rounded-lg border border-gray-300 bg-white px-3 py-2 text-sm text-gray-900 placeholder-gray-400 focus:border-purple-500 focus:outline-none focus:ring-2 focus:ring-purple-200"
          />
        </div>
      </div>

      {loading && <LoadingSpinner />}

      {error && (
        <p className="text-sm text-red-600">Failed to load results. Please try again.</p>
      )}

      {data && !loading && (
        <>
          <p className="mb-4 text-sm text-gray-500">
            {data.total} result{data.total !== 1 ? "s" : ""}
          </p>
          <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
            {data.products.map((p) => (
              <ProductCard key={p.id} product={p} />
            ))}
          </div>
          {data.products.length === 0 && (
            <p className="text-center text-gray-400 py-12">No products found.</p>
          )}
        </>
      )}
    </div>
  );
}
