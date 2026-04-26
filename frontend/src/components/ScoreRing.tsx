interface Props {
  score: number | null;
  size?: number;
  strokeWidth?: number;
}

export default function ScoreRing({ score, size = 120, strokeWidth = 10 }: Props) {
  const clamped = score == null ? 0 : Math.max(0, Math.min(100, score));
  const radius = (size - strokeWidth) / 2;
  const circumference = 2 * Math.PI * radius;
  const offset = circumference - (clamped / 100) * circumference;

  const color =
    score == null
      ? "text-slate-200"
      : clamped >= 80
      ? "text-emerald-500"
      : clamped >= 60
      ? "text-brand-500"
      : clamped >= 40
      ? "text-amber-500"
      : "text-red-500";

  return (
    <div
      className="relative inline-flex items-center justify-center"
      style={{ width: size, height: size }}
      aria-label={`fit score ${score ?? "not yet scored"}`}
    >
      <svg width={size} height={size} className="-rotate-90">
        <circle
          cx={size / 2}
          cy={size / 2}
          r={radius}
          strokeWidth={strokeWidth}
          className="fill-none stroke-slate-100"
        />
        {score != null && (
          <circle
            cx={size / 2}
            cy={size / 2}
            r={radius}
            strokeWidth={strokeWidth}
            strokeDasharray={circumference}
            strokeDashoffset={offset}
            strokeLinecap="round"
            className={`fill-none ${color} transition-all duration-500 ease-out`}
            stroke="currentColor"
          />
        )}
      </svg>
      <div className="absolute inset-0 flex flex-col items-center justify-center">
        {score != null ? (
          <>
            <span className="text-3xl font-semibold tabular-nums text-slate-900">{score}</span>
            <span className="text-[10px] text-slate-500 uppercase tracking-wider">fit score</span>
          </>
        ) : (
          <span className="text-xs text-slate-400">not scored</span>
        )}
      </div>
    </div>
  );
}
