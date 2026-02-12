import LoadingSpinner from "../components/ui/LoadingSpinner";
import AllergenCard from "../components/allergen/AllergenCard";
import { useFetch } from "../hooks/useFetch";
import { getAllergens } from "../services/allergens";

export default function AllergensPage() {
  const { data: allergens, loading, error } = useFetch((signal) => getAllergens(signal), []);

  return (
    <div className="mx-auto max-w-7xl px-4 sm:px-6 lg:px-8 py-8">
      <h1 className="text-2xl font-bold text-gray-900 mb-2">The 26 EU-Regulated Allergens</h1>
      <p className="text-sm text-gray-500 mb-6">
        These allergens must be disclosed on product labels in the EU when present above threshold concentrations.
      </p>

      {loading && <LoadingSpinner />}
      {error && <p className="text-sm text-red-600">Failed to load allergens.</p>}

      {allergens && (
        <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
          {allergens.map((a) => (
            <AllergenCard key={a.id} allergen={a} />
          ))}
        </div>
      )}
    </div>
  );
}
