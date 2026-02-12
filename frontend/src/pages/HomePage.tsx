import { useState } from "react";
import { useNavigate } from "react-router-dom";
import SearchBar from "../components/ui/SearchBar";
import Card from "../components/ui/Card";
import LoadingSpinner from "../components/ui/LoadingSpinner";
import { useFetch } from "../hooks/useFetch";
import { getStatsOverview } from "../services/stats";

const steps = [
  { title: "Search", desc: "Find a perfume by name or brand." },
  { title: "Analyze", desc: "Our models predict allergen presence from notes and metadata." },
  { title: "Decide", desc: "See risk levels and make informed choices." },
];

export default function HomePage() {
  const [query, setQuery] = useState("");
  const navigate = useNavigate();
  const { data: stats, loading } = useFetch((signal) => getStatsOverview(signal), []);

  function handleSearch() {
    if (query.trim()) {
      navigate(`/search?q=${encodeURIComponent(query.trim())}`);
    }
  }

  const brands = stats?.products_by_scent_family
    ? Object.keys(stats.products_by_scent_family).length
    : 0;

  return (
    <div>
      {/* Hero */}
      <section className="bg-gradient-to-br from-purple-700 to-purple-500 text-white">
        <div className="mx-auto max-w-3xl px-4 py-20 text-center">
          <h1 className="text-4xl font-bold tracking-tight sm:text-5xl">
            Know what's in your fragrance
          </h1>
          <p className="mt-4 text-lg text-purple-100">
            Predict the 26 EU-regulated allergens in any perfume using machine learning.
          </p>
          <div className="mt-8">
            <SearchBar
              value={query}
              onChange={setQuery}
              onSubmit={handleSearch}
              placeholder="Search by perfume name or brand..."
              large
            />
          </div>
        </div>
      </section>

      {/* Stats */}
      <section className="mx-auto max-w-7xl px-4 sm:px-6 lg:px-8 -mt-8">
        {loading ? (
          <LoadingSpinner />
        ) : stats ? (
          <div className="grid grid-cols-2 gap-4 sm:grid-cols-4">
            {[
              { label: "Products", value: stats.total_products.toLocaleString() },
              { label: "Scent Families", value: String(brands) },
              { label: "Verified Disclosures", value: stats.verified_disclosures.toLocaleString() },
              { label: "Allergens Tracked", value: stats.total_allergens.toString() },
            ].map((s) => (
              <Card key={s.label} className="text-center">
                <p className="text-2xl font-bold text-purple-600">{s.value}</p>
                <p className="text-sm text-gray-500">{s.label}</p>
              </Card>
            ))}
          </div>
        ) : null}
      </section>

      {/* How it works */}
      <section className="mx-auto max-w-7xl px-4 sm:px-6 lg:px-8 py-16">
        <h2 className="text-2xl font-bold text-gray-900 text-center mb-8">How it works</h2>
        <div className="grid gap-6 sm:grid-cols-3">
          {steps.map((step, i) => (
            <Card key={step.title} className="text-center">
              <div className="mx-auto mb-3 flex h-10 w-10 items-center justify-center rounded-full bg-purple-100 text-purple-700 font-bold">
                {i + 1}
              </div>
              <h3 className="font-semibold text-gray-900">{step.title}</h3>
              <p className="mt-1 text-sm text-gray-500">{step.desc}</p>
            </Card>
          ))}
        </div>
      </section>
    </div>
  );
}
