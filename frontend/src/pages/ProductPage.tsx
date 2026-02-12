import { useParams } from "react-router-dom";
import Card from "../components/ui/Card";
import Badge from "../components/ui/Badge";
import LoadingSpinner from "../components/ui/LoadingSpinner";
import NotePyramid from "../components/product/NotePyramid";
import PredictionSummary from "../components/prediction/PredictionSummary";
import AllergenList from "../components/prediction/AllergenList";
import { useFetch } from "../hooks/useFetch";
import { getProduct } from "../services/products";
import { getProductPredictions } from "../services/predictions";

export default function ProductPage() {
  const { id } = useParams<{ id: string }>();
  const productId = Number(id);

  const { data: product, loading: pLoading, error: pError } = useFetch(
    (signal) => getProduct(productId, signal),
    [productId],
  );

  const { data: predictions, loading: predLoading } = useFetch(
    (signal) => getProductPredictions(productId, signal),
    [productId],
  );

  if (pLoading) return <LoadingSpinner />;
  if (pError || !product) {
    return (
      <div className="mx-auto max-w-4xl px-4 py-12 text-center">
        <p className="text-gray-500">Product not found.</p>
      </div>
    );
  }

  const lowRiskCount = predictions
    ? predictions.predictions.filter((p) => p.probability < 0.4 && p.probability > 0).length
    : 0;

  return (
    <div className="mx-auto max-w-4xl px-4 sm:px-6 lg:px-8 py-8 space-y-6">
      {/* Header */}
      <div>
        <div className="flex items-center gap-3 flex-wrap">
          <h1 className="text-3xl font-bold text-gray-900">{product.name}</h1>
          {product.concentration_type && (
            <Badge variant="purple">{product.concentration_type}</Badge>
          )}
        </div>
        <p className="mt-1 text-lg text-gray-500">{product.brand}</p>
        <div className="mt-2 flex flex-wrap gap-3 text-sm text-gray-500">
          {product.year_released && <span>Released {product.year_released}</span>}
          {product.scent_family && (
            <span className="capitalize">{product.scent_family}</span>
          )}
          {product.gender_target && (
            <span className="capitalize">{product.gender_target}</span>
          )}
          {product.is_in_production ? (
            <Badge variant="low">In production</Badge>
          ) : (
            <Badge variant="neutral">Discontinued</Badge>
          )}
        </div>
      </div>

      {/* Notes */}
      <Card>
        <h2 className="text-lg font-semibold text-gray-900 mb-4">Note Pyramid</h2>
        <NotePyramid
          top={product.notes_top ?? []}
          heart={product.notes_heart ?? []}
          base={product.notes_base ?? []}
        />
      </Card>

      {/* Predictions */}
      {predLoading ? (
        <LoadingSpinner />
      ) : predictions ? (
        <>
          <PredictionSummary
            high={predictions.high_risk_count}
            medium={predictions.medium_risk_count}
            low={lowRiskCount}
          />

          {predictions.warnings.length > 0 && (
            <div className="rounded-lg border border-amber-200 bg-amber-50 p-4">
              <p className="text-sm font-medium text-amber-800">Warnings</p>
              <ul className="mt-1 list-disc ml-4 text-sm text-amber-700">
                {predictions.warnings.map((w, i) => (
                  <li key={i}>{w}</li>
                ))}
              </ul>
            </div>
          )}

          <Card>
            <div className="flex items-center justify-between mb-4">
              <h2 className="text-lg font-semibold text-gray-900">Allergen Predictions</h2>
              <span className="text-xs text-gray-400">
                {predictions.prediction_method} &middot; {predictions.model_version}
              </span>
            </div>
            <AllergenList predictions={predictions.predictions} />
          </Card>
        </>
      ) : null}
    </div>
  );
}
