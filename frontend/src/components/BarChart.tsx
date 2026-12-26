"use client";

interface Datum {
  label: string;
  value: number;
}

export function BarChart({
  data,
  color = "#10b981",
  valuePrefix = "",
  height = 180,
}: {
  data: Datum[];
  color?: string;
  valuePrefix?: string;
  height?: number;
}) {
  if (!data.length) {
    return (
      <div className="flex h-44 items-center justify-center text-sm text-slate-500">
        No records yet.
      </div>
    );
  }
  const maxVal = Math.max(...data.map((d) => d.value), 1);

  return (
    <div className="w-full" style={{ minHeight: height }}>
      <div className="flex items-end gap-2" style={{ height: height - 28 }}>
        {data.map((d) => {
          const pct = Math.max(4, Math.round((d.value / maxVal) * 100));
          return (
            <div key={d.label} className="group flex flex-1 flex-col items-center justify-end gap-1 h-full">
              <span className="text-[11px] font-medium text-slate-400 opacity-0 transition group-hover:opacity-100">
                {valuePrefix}
                {d.value.toLocaleString()}
              </span>
              <div
                className="w-full max-w-[44px] rounded-t-lg transition-all duration-300 hover:brightness-110"
                style={{ height: `${pct}%`, backgroundColor: color }}
                title={`${d.label}: ${valuePrefix}${d.value.toLocaleString()}`}
              />
            </div>
          );
        })}
      </div>
      <div className="mt-2 flex gap-2 border-t border-slate-800 pt-2">
        {data.map((d) => (
          <div key={d.label} className="flex-1 truncate text-center text-[11px] text-slate-400">
            {d.label}
          </div>
        ))}
      </div>
    </div>
  );
}