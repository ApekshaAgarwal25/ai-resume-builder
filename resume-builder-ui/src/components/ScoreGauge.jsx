/**
 * Signature element: a half-circle "instrument dial" reading of the ATS
 * score, echoing the audit/inspection framing of the whole dashboard.
 * Built with a single arc path + stroke-dasharray, no external chart lib.
 */
export default function ScoreGauge({ score }) {
  const size = 148;
  const cx = size / 2;
  const cy = size / 2 + 6;
  const r = 58;
  const strokeWidth = 12;

  const circumference = Math.PI * r; // length of a half-circle arc
  const pct = Math.max(0, Math.min(100, score)) / 100;
  const dashOffset = circumference * (1 - pct);

  let tone = "flag";
  let toneColor = "var(--flag)";
  if (score >= 75) {
    tone = "pass";
    toneColor = "var(--pass)";
  } else if (score >= 50) {
    tone = "warn";
    toneColor = "var(--gold-hover)";
  }

  const arcPath = `M ${cx - r},${cy} A ${r},${r} 0 0 1 ${cx + r},${cy}`;

  return (
    <div className="gauge-wrap">
      <svg width={size} height={size / 2 + 22} viewBox={`0 0 ${size} ${size / 2 + 22}`}>
        {/* track */}
        <path
          d={arcPath}
          fill="none"
          stroke="var(--line)"
          strokeWidth={strokeWidth}
          strokeLinecap="round"
        />
        {/* value */}
        <path
          d={arcPath}
          fill="none"
          stroke={toneColor}
          strokeWidth={strokeWidth}
          strokeLinecap="round"
          strokeDasharray={circumference}
          strokeDashoffset={dashOffset}
          style={{ transition: "stroke-dashoffset 0.8s ease, stroke 0.3s ease" }}
        />
        {/* tick marks at 0 / 50 / 100 */}
        {[0, 0.5, 1].map((t) => {
          const angle = Math.PI * (1 - t);
          const x1 = cx + (r - strokeWidth / 2 - 2) * Math.cos(angle);
          const y1 = cy - (r - strokeWidth / 2 - 2) * Math.sin(angle);
          const x2 = cx + (r + strokeWidth / 2 + 2) * Math.cos(angle);
          const y2 = cy - (r + strokeWidth / 2 + 2) * Math.sin(angle);
          return (
            <line
              key={t}
              x1={x1}
              y1={y1}
              x2={x2}
              y2={y2}
              stroke="var(--ink-faint)"
              strokeWidth={1.5}
            />
          );
        })}
        <text
          x={cx}
          y={cy - 6}
          textAnchor="middle"
          fontFamily="var(--font-mono)"
          fontSize="30"
          fontWeight="600"
          fill="var(--ink)"
        >
          {score}
        </text>
        <text
          x={cx}
          y={cy + 14}
          textAnchor="middle"
          fontFamily="var(--font-mono)"
          fontSize="10"
          letterSpacing="0.08em"
          fill="var(--ink-faint)"
        >
          / 100
        </text>
      </svg>
    </div>
  );
}
