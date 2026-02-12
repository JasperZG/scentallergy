import Card from "../ui/Card";

interface PredictionSummaryProps {
  high: number;
  medium: number;
  low: number;
}

export default function PredictionSummary({ high, medium, low }: PredictionSummaryProps) {
  return (
    <Card>
      <h3 className="text-sm font-semibold text-gray-700 mb-3">Prediction Summary</h3>
      <div className="grid grid-cols-3 gap-4 text-center">
        <div>
          <p className="text-2xl font-bold text-red-600">{high}</p>
          <p className="text-xs text-gray-500">High risk</p>
        </div>
        <div>
          <p className="text-2xl font-bold text-amber-600">{medium}</p>
          <p className="text-xs text-gray-500">Medium risk</p>
        </div>
        <div>
          <p className="text-2xl font-bold text-green-600">{low}</p>
          <p className="text-xs text-gray-500">Low risk</p>
        </div>
      </div>
    </Card>
  );
}
