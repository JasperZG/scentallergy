import { useState } from "react";
import Card from "../components/ui/Card";
import LoadingSpinner from "../components/ui/LoadingSpinner";
import BarChart from "../components/charts/BarChart";
import LineChart from "../components/charts/LineChart";
import { useFetch } from "../hooks/useFetch";
import { useDebounce } from "../hooks/useDebounce";
import {
  getStatsOverview,
  getAllergenPrevalence,
  getBrandAnalysis,
} from "../services/stats";

export default function DashboardPage() {
  const { data: stats, loading: statsLoading } = useFetch((signal) => getStatsOverview(signal), []);
  const { data: prevalence, loading: prevLoading } = useFetch((signal) => getAllergenPrevalence(signal), []);

  const [brandQuery, setBrandQuery] = useState("");
  const debouncedBrand = useDebounce(brandQuery, 500);
  const { data: brandData, loading: brandLoading } = useFetch(
    (signal) => (debouncedBrand ? getBrandAnalysis(debouncedBrand, signal) : Promise.resolve(null)),
    [debouncedBrand],
  );

  // Build decade bar chart items from overview stats
  const decadeItems = stats
    ? Object.entries(stats.products_by_decade)
        .map(([decade, count]) => ({ label: `${decade}s`, value: count }))
        .sort((a, b) => a.label.localeCompare(b.label))
    : [];

  // Build line chart series from prevalence data
  // Backend returns: { prevalence_by_allergen: { "Linalool": { "2010": 45.2, "2011": 46.1 } } }
  const series = (() => {
    if (!prevalence?.prevalence_by_allergen) return [];
    const colors = ["#7c3aed", "#ef4444", "#f59e0b", "#22c55e", "#3b82f6", "#ec4899"];
    return Object.entries(prevalence.prevalence_by_allergen)
      .slice(0, 6)
      .map(([allergenName, yearData], i) => ({
        label: allergenName,
        data: Object.entries(yearData).map(([year, pct]) => ({
          x: Number(year),
          y: pct,
        })),
        color: colors[i % colors.length],
      }));
  })();

  return (
    <div className="mx-auto max-w-7xl px-4 sm:px-6 lg:px-8 py-8 space-y-8">
      <h1 className="text-2xl font-bold text-gray-900">Dashboard</h1>

      {/* Overview stats */}
      {statsLoading ? (
        <LoadingSpinner />
      ) : stats ? (
        <div className="grid grid-cols-2 gap-4 sm:grid-cols-4">
          {[
            { label: "Products", value: stats.total_products.toLocaleString() },
            {
              label: "Scent Families",
              value: String(Object.keys(stats.products_by_scent_family).length),
            },
            { label: "Verified Disclosures", value: stats.verified_disclosures.toLocaleString() },
            { label: "Allergens", value: stats.total_allergens.toString() },
          ].map((s) => (
            <Card key={s.label} className="text-center">
              <p className="text-2xl font-bold text-purple-600">{s.value}</p>
              <p className="text-sm text-gray-500">{s.label}</p>
            </Card>
          ))}
        </div>
      ) : null}

      {/* Decade distribution */}
      <Card>
        <h2 className="text-lg font-semibold text-gray-900 mb-4">Products by Decade</h2>
        {statsLoading ? (
          <LoadingSpinner />
        ) : decadeItems.length > 0 ? (
          <BarChart items={decadeItems} />
        ) : (
          <p className="text-sm text-gray-400">No data available.</p>
        )}
      </Card>

      {/* Prevalence trends */}
      <Card>
        <h2 className="text-lg font-semibold text-gray-900 mb-4">Allergen Prevalence Trends</h2>
        {prevLoading ? (
          <LoadingSpinner />
        ) : series.length > 0 ? (
          <LineChart series={series} xLabel="Year" yLabel="Prevalence %" />
        ) : (
          <p className="text-sm text-gray-400">No trend data available.</p>
        )}
      </Card>

      {/* Brand analysis */}
      <Card>
        <h2 className="text-lg font-semibold text-gray-900 mb-4">Brand Analysis</h2>
        <input
          type="text"
          value={brandQuery}
          onChange={(e) => setBrandQuery(e.target.value)}
          placeholder="Enter brand name..."
          className="w-full max-w-sm rounded-lg border border-gray-300 bg-white px-3 py-2 text-sm text-gray-900 placeholder-gray-400 focus:border-purple-500 focus:outline-none focus:ring-2 focus:ring-purple-200 mb-4"
        />
        {brandLoading && <LoadingSpinner />}
        {brandData && !brandLoading && brandData.product_count > 0 && (
          <div className="space-y-2 text-sm">
            <p>
              <span className="text-gray-500">Brand:</span>{" "}
              <span className="font-medium">{brandData.brand}</span>
            </p>
            <p>
              <span className="text-gray-500">Products:</span>{" "}
              <span className="font-medium">{brandData.product_count}</span>
            </p>
            {brandData.scent_families.length > 0 && (
              <div>
                <span className="text-gray-500">Scent families:</span>
                <div className="mt-1 flex flex-wrap gap-1">
                  {brandData.scent_families.map((f) => (
                    <span key={f} className="rounded bg-gray-100 px-2 py-0.5 text-xs text-gray-600">
                      {f}
                    </span>
                  ))}
                </div>
              </div>
            )}
            {brandData.most_common_allergens.length > 0 && (
              <div>
                <span className="text-gray-500">Most common allergens:</span>
                <div className="mt-1 flex flex-wrap gap-1">
                  {brandData.most_common_allergens.map((a) => (
                    <span
                      key={a.allergen}
                      className="rounded bg-purple-50 px-2 py-0.5 text-xs text-purple-600"
                    >
                      {a.allergen} ({a.count})
                    </span>
                  ))}
                </div>
              </div>
            )}
          </div>
        )}
        {brandData && brandData.product_count === 0 && (
          <p className="text-sm text-gray-400">No products found for "{brandData.brand}".</p>
        )}
        {!brandData && debouncedBrand && !brandLoading && (
          <p className="text-sm text-gray-400">No data found for "{debouncedBrand}".</p>
        )}
      </Card>
    </div>
  );
}
