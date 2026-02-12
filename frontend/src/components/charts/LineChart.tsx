interface DataPoint {
  x: number;
  y: number;
}

interface LineSeries {
  label: string;
  data: DataPoint[];
  color: string;
}

interface LineChartProps {
  series: LineSeries[];
  width?: number;
  height?: number;
  xLabel?: string;
  yLabel?: string;
}

export default function LineChart({
  series,
  width = 600,
  height = 300,
  xLabel,
  yLabel,
}: LineChartProps) {
  if (series.length === 0) {
    return <p className="text-sm text-gray-400">No data available.</p>;
  }

  const pad = { top: 20, right: 20, bottom: 40, left: 50 };
  const chartW = width - pad.left - pad.right;
  const chartH = height - pad.top - pad.bottom;

  const allPoints = series.flatMap((s) => s.data);
  const xMin = Math.min(...allPoints.map((p) => p.x));
  const xMax = Math.max(...allPoints.map((p) => p.x));
  const yMin = 0;
  const yMax = Math.max(...allPoints.map((p) => p.y), 1);

  function sx(x: number) {
    return pad.left + ((x - xMin) / (xMax - xMin || 1)) * chartW;
  }
  function sy(y: number) {
    return pad.top + chartH - ((y - yMin) / (yMax - yMin || 1)) * chartH;
  }

  const xTicks = 5;
  const yTicks = 5;

  return (
    <svg viewBox={`0 0 ${width} ${height}`} className="w-full" style={{ maxWidth: width }}>
      {/* Grid lines */}
      {Array.from({ length: yTicks + 1 }, (_, i) => {
        const val = yMin + (i / yTicks) * (yMax - yMin);
        return (
          <g key={`y-${i}`}>
            <line x1={pad.left} y1={sy(val)} x2={width - pad.right} y2={sy(val)} stroke="#e5e7eb" />
            <text x={pad.left - 8} y={sy(val) + 4} textAnchor="end" className="fill-gray-400" fontSize={10}>
              {Math.round(val)}
            </text>
          </g>
        );
      })}

      {/* X axis ticks */}
      {Array.from({ length: xTicks + 1 }, (_, i) => {
        const val = Math.round(xMin + (i / xTicks) * (xMax - xMin));
        return (
          <text key={`x-${i}`} x={sx(val)} y={height - pad.bottom + 16} textAnchor="middle" className="fill-gray-400" fontSize={10}>
            {val}
          </text>
        );
      })}

      {/* Lines */}
      {series.map((s) => {
        if (s.data.length < 2) return null;
        const sorted = [...s.data].sort((a, b) => a.x - b.x);
        const d = sorted.map((p, i) => `${i === 0 ? "M" : "L"}${sx(p.x)},${sy(p.y)}`).join(" ");
        return <path key={s.label} d={d} fill="none" stroke={s.color} strokeWidth={2} />;
      })}

      {/* Labels */}
      {xLabel && (
        <text x={pad.left + chartW / 2} y={height - 4} textAnchor="middle" className="fill-gray-500" fontSize={11}>
          {xLabel}
        </text>
      )}
      {yLabel && (
        <text
          x={12}
          y={pad.top + chartH / 2}
          textAnchor="middle"
          className="fill-gray-500"
          fontSize={11}
          transform={`rotate(-90, 12, ${pad.top + chartH / 2})`}
        >
          {yLabel}
        </text>
      )}

      {/* Legend */}
      {series.map((s, i) => (
        <g key={s.label} transform={`translate(${pad.left + i * 120}, ${pad.top - 8})`}>
          <rect width={12} height={3} fill={s.color} rx={1} />
          <text x={16} y={4} className="fill-gray-600" fontSize={10}>{s.label}</text>
        </g>
      ))}
    </svg>
  );
}
