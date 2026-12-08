/**
 * A band of wheat drawn in SVG. Used at the foot of the sidebar and behind
 * the banner when no photograph has been supplied, so the interface looks
 * like a farm tool rather than a form even with no image files present.
 */
export default function FieldStrip({
  height = 90,
  tone = "dark",
}: {
  height?: number;
  tone?: "dark" | "light";
}) {
  const stalk = tone === "dark" ? "#2f6b3c" : "#d99b28";
  const head = tone === "dark" ? "#4c8f52" : "#f0c96a";
  const ground = tone === "dark" ? "#0e2f18" : "#1e5631";

  return (
    <svg
      viewBox="0 0 400 100"
      width="100%"
      height={height}
      preserveAspectRatio="none"
      aria-hidden="true"
      style={{ display: "block" }}
    >
      {Array.from({ length: 30 }).map((_, i) => {
        const x = 6 + i * 13.5 + ((i * 7) % 5);
        const h = 52 + ((i * 23) % 26);
        const lean = ((i % 3) - 1) * 3;
        return (
          <g key={i} stroke={stalk} strokeWidth="2" strokeLinecap="round" fill="none">
            <path d={`M${x} 100 Q ${x + lean} ${100 - h / 2} ${x + lean * 2} ${100 - h}`} />
            {[0, 1, 2, 3].map((k) => {
              const y = 100 - h + 8 + k * 9;
              const t = (100 - y) / h;
              const cx = x + lean * 2 * t;
              return (
                <g key={k} stroke={head}>
                  <path d={`M${cx} ${y} q -5 -3 -7 -8`} />
                  <path d={`M${cx} ${y} q 5 -3 7 -8`} />
                </g>
              );
            })}
          </g>
        );
      })}
      <rect x="0" y="92" width="400" height="8" fill={ground} />
    </svg>
  );
}
