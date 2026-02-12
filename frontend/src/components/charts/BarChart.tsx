interface BarChartItem {
  label: string;
  value: number;
}

interface BarChartProps {
  items: BarChartItem[];
  maxValue?: number;
  color?: string;
}

export default function BarChart({ items, maxValue, color = "bg-purple-500" }: BarChartProps) {
  const max = maxValue ?? Math.max(...items.map((i) => i.value), 1);

  return (
    <div className="space-y-2">
      {items.map((item) => (
        <div key={item.label} className="flex items-center gap-3">
          <span className="w-20 shrink-0 text-xs text-gray-600 text-right">{item.label}</span>
          <div className="flex-1 h-5 rounded bg-gray-100 overflow-hidden">
            <div
              className={`h-full rounded ${color} transition-all`}
              style={{ width: `${(item.value / max) * 100}%` }}
            />
          </div>
          <span className="w-12 text-xs text-gray-500 text-right">{item.value.toLocaleString()}</span>
        </div>
      ))}
    </div>
  );
}
