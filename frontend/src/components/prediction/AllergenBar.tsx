import { useState } from "react";
import type { AllergenPrediction } from "../../types/prediction";
import RiskBadge from "./RiskBadge";

interface AllergenBarProps {
  prediction: AllergenPrediction;
}

function barColor(prob: number): string {
  if (prob >= 0.6) return "bg-red-500";
  if (prob >= 0.3) return "bg-amber-500";
  return "bg-green-500";
}

export default function AllergenBar({ prediction }: AllergenBarProps) {
  const [expanded, setExpanded] = useState(false);
  const pct = Math.round(prediction.probability * 100);

  return (
    <div className="border-b border-gray-100 py-2 last:border-b-0">
      <button
        onClick={() => setExpanded(!expanded)}
        className="flex w-full items-center gap-3 text-left"
      >
        <span className="w-44 shrink-0 text-sm font-medium text-gray-700 truncate">
          {prediction.allergen_name}
        </span>

        <div className="flex-1 h-4 rounded-full bg-gray-100 overflow-hidden">
          <div
            className={`h-full rounded-full transition-all ${barColor(prediction.probability)}`}
            style={{ width: `${pct}%` }}
          />
        </div>

        <span className="w-12 text-right text-sm font-mono text-gray-600">{pct}%</span>

        <RiskBadge level={prediction.confidence_level} />

        <svg
          className={`h-4 w-4 text-gray-400 transition-transform ${expanded ? "rotate-180" : ""}`}
          fill="none"
          stroke="currentColor"
          viewBox="0 0 24 24"
        >
          <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M19 9l-7 7-7-7" />
        </svg>
      </button>

      {expanded && (
        <div className="mt-2 ml-44 pl-3 space-y-1 text-xs text-gray-500">
          {prediction.cas_number && (
            <p>CAS: {prediction.cas_number}</p>
          )}
          {prediction.concentration_min != null && prediction.concentration_max != null && (
            <p>
              Estimated concentration: {prediction.concentration_min}% &ndash;{" "}
              {prediction.concentration_max}%
            </p>
          )}
          {prediction.notes_matched.length > 0 && (
            <p>
              Matched notes: {prediction.notes_matched.join(", ")}
            </p>
          )}
          {prediction.evidence.length > 0 && (
            <div>
              <p className="font-medium text-gray-600">Evidence:</p>
              <ul className="list-disc ml-4">
                {prediction.evidence.map((e, i) => (
                  <li key={i}>
                    {e.reasoning ?? e.type ?? "Rule-based inference"}
                  </li>
                ))}
              </ul>
            </div>
          )}
        </div>
      )}
    </div>
  );
}
