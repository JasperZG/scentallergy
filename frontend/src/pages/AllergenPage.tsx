import { useParams } from "react-router-dom";
import Card from "../components/ui/Card";
import Badge from "../components/ui/Badge";
import LoadingSpinner from "../components/ui/LoadingSpinner";
import { useFetch } from "../hooks/useFetch";
import { getAllergen } from "../services/allergens";

function statusVariant(status: string | null) {
  if (status === "banned") return "high" as const;
  if (status === "restricted") return "medium" as const;
  return "low" as const;
}

export default function AllergenPage() {
  const { id } = useParams<{ id: string }>();
  const allergenId = Number(id);

  const { data: allergen, loading, error } = useFetch(
    (signal) => getAllergen(allergenId, signal),
    [allergenId],
  );

  if (loading) return <LoadingSpinner />;
  if (error || !allergen) {
    return (
      <div className="mx-auto max-w-4xl px-4 py-12 text-center">
        <p className="text-gray-500">Allergen not found.</p>
      </div>
    );
  }

  const scentProfile = allergen.scent_profile ?? [];
  const naturalSources = allergen.natural_sources ?? [];

  return (
    <div className="mx-auto max-w-4xl px-4 sm:px-6 lg:px-8 py-8 space-y-6">
      <div>
        <div className="flex items-center gap-3">
          <h1 className="text-3xl font-bold text-gray-900">{allergen.common_name}</h1>
          <Badge variant={statusVariant(allergen.ifra_restriction_status)}>
            {allergen.ifra_restriction_status ?? "none"}
          </Badge>
        </div>
        <p className="mt-1 text-gray-500">{allergen.inci_name}</p>
      </div>

      <div className="grid gap-4 sm:grid-cols-2">
        <Card>
          <h2 className="text-sm font-semibold text-gray-700 mb-3">Chemical Info</h2>
          <dl className="space-y-2 text-sm">
            {allergen.cas_number && (
              <div className="flex justify-between">
                <dt className="text-gray-500">CAS Number</dt>
                <dd className="font-mono text-gray-900">{allergen.cas_number}</dd>
              </div>
            )}
            {allergen.molecular_formula && (
              <div className="flex justify-between">
                <dt className="text-gray-500">Formula</dt>
                <dd className="font-mono text-gray-900">{allergen.molecular_formula}</dd>
              </div>
            )}
            {allergen.molecular_weight != null && (
              <div className="flex justify-between">
                <dt className="text-gray-500">Molecular Weight</dt>
                <dd className="text-gray-900">{allergen.molecular_weight} g/mol</dd>
              </div>
            )}
            {allergen.eu_disclosure_threshold != null && (
              <div className="flex justify-between">
                <dt className="text-gray-500">Disclosure Threshold</dt>
                <dd className="text-gray-900">{allergen.eu_disclosure_threshold}%</dd>
              </div>
            )}
            {allergen.smiles && (
              <div className="flex justify-between">
                <dt className="text-gray-500">SMILES</dt>
                <dd className="font-mono text-gray-900 text-xs break-all">{allergen.smiles}</dd>
              </div>
            )}
            {allergen.pubchem_cid != null && (
              <div className="flex justify-between">
                <dt className="text-gray-500">PubChem CID</dt>
                <dd className="text-gray-900">{allergen.pubchem_cid}</dd>
              </div>
            )}
          </dl>
        </Card>

        <Card>
          <h2 className="text-sm font-semibold text-gray-700 mb-3">Profile</h2>
          <div className="space-y-3">
            {scentProfile.length > 0 && (
              <div>
                <p className="text-xs text-gray-500 mb-1">Scent profile</p>
                <div className="flex flex-wrap gap-1">
                  {scentProfile.map((s) => (
                    <span key={s} className="rounded bg-purple-50 px-2 py-0.5 text-xs text-purple-600">
                      {s}
                    </span>
                  ))}
                </div>
              </div>
            )}
            {naturalSources.length > 0 && (
              <div>
                <p className="text-xs text-gray-500 mb-1">Natural sources</p>
                <div className="flex flex-wrap gap-1">
                  {naturalSources.map((s) => (
                    <span key={s} className="rounded bg-green-50 px-2 py-0.5 text-xs text-green-600">
                      {s}
                    </span>
                  ))}
                </div>
              </div>
            )}
            {allergen.sensitization_rate != null && (
              <div>
                <p className="text-xs text-gray-500">Sensitization rate</p>
                <p className="text-sm font-medium text-gray-900">{allergen.sensitization_rate}%</p>
              </div>
            )}
            {allergen.ifra_restriction_date && (
              <div>
                <p className="text-xs text-gray-500">Restriction date</p>
                <p className="text-sm font-medium text-gray-900">{allergen.ifra_restriction_date}</p>
              </div>
            )}
          </div>
        </Card>
      </div>

      {(allergen.typical_concentration_min != null || allergen.typical_concentration_max != null) && (
        <Card>
          <h2 className="text-sm font-semibold text-gray-700 mb-3">Concentration Data</h2>
          <div className="grid grid-cols-2 gap-4 text-center">
            {allergen.typical_concentration_min != null && allergen.typical_concentration_max != null && (
              <div>
                <p className="text-lg font-bold text-gray-900">
                  {allergen.typical_concentration_min}% &ndash; {allergen.typical_concentration_max}%
                </p>
                <p className="text-xs text-gray-500">Typical concentration range</p>
              </div>
            )}
          </div>
        </Card>
      )}
    </div>
  );
}
