import type { AllergenPrediction } from "../../types/prediction";
import AllergenBar from "./AllergenBar";

interface AllergenListProps {
  predictions: AllergenPrediction[];
}

export default function AllergenList({ predictions }: AllergenListProps) {
  const sorted = [...predictions].sort((a, b) => b.probability - a.probability);

  return (
    <div>
      {sorted.map((p) => (
        <AllergenBar key={p.allergen_id} prediction={p} />
      ))}
    </div>
  );
}
