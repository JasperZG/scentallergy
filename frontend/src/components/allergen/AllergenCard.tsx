import { Link } from "react-router-dom";
import Badge from "../ui/Badge";
import type { Allergen } from "../../types/allergen";

interface AllergenCardProps {
  allergen: Allergen;
}

function statusVariant(status: string | null) {
  if (status === "banned") return "high" as const;
  if (status === "restricted") return "medium" as const;
  return "low" as const;
}

export default function AllergenCard({ allergen }: AllergenCardProps) {
  const scentProfile = allergen.scent_profile ?? [];
  const naturalSources = allergen.natural_sources ?? [];

  return (
    <Link
      to={`/allergens/${allergen.id}`}
      className="block rounded-lg border border-gray-200 bg-white p-4 shadow-sm transition-shadow hover:shadow-md"
    >
      <div className="flex items-start justify-between">
        <h3 className="font-semibold text-gray-900">{allergen.common_name}</h3>
        <Badge variant={statusVariant(allergen.ifra_restriction_status)}>
          {allergen.ifra_restriction_status ?? "none"}
        </Badge>
      </div>

      <p className="mt-1 text-xs text-gray-500">{allergen.inci_name}</p>

      {allergen.cas_number && (
        <p className="mt-1 text-xs text-gray-400">CAS {allergen.cas_number}</p>
      )}

      {scentProfile.length > 0 && (
        <div className="mt-3 flex flex-wrap gap-1">
          {scentProfile.map((s) => (
            <span key={s} className="rounded bg-purple-50 px-1.5 py-0.5 text-xs text-purple-600">
              {s}
            </span>
          ))}
        </div>
      )}

      {naturalSources.length > 0 && (
        <p className="mt-2 text-xs text-gray-500">
          Found in: {naturalSources.slice(0, 3).join(", ")}
          {naturalSources.length > 3 && ` +${naturalSources.length - 3} more`}
        </p>
      )}
    </Link>
  );
}
