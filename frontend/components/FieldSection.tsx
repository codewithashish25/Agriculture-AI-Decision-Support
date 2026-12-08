"use client";

import { useRouter } from "next/navigation";
import type { ModuleStatus } from "@/types/predictions";

/**
 * The home page's one bold element: a cross-section of a field. Each module
 * is a survey stake driven in at the depth it works at — from the crop in
 * the air down through the soil the recommender reads. A filled flag means
 * the model is loaded and the page will work.
 */
const STAKES = [
  { x: 150, depth: 96, label: "Disease", sub: "leaf", href: "/disease", key: "disease" },
  { x: 330, depth: 150, label: "Price", sub: "market", href: "/price", key: "price" },
  { x: 510, depth: 205, label: "Yield", sub: "season + area", href: "/yield", key: "yield" },
  { x: 690, depth: 258, label: "Crop", sub: "soil nutrients", href: "/crop", key: "crop" },
] as const;

export default function FieldSection({ status }: { status: ModuleStatus | null }) {
  const router = useRouter();

  return (
    <svg
      viewBox="0 0 840 330"
      width="100%"
      role="img"
      aria-label="Cross-section of a field with the four modules marked at the depth each one works at"
      style={{ display: "block", border: "1px solid var(--rule)", background: "var(--sky)" }}
    >
      {/* soil horizons */}
      <rect x="0" y="118" width="840" height="60" fill="var(--soil-1)" />
      <rect x="0" y="178" width="840" height="66" fill="var(--soil-2)" />
      <rect x="0" y="244" width="840" height="86" fill="var(--soil-3)" />
      <line x1="0" y1="118" x2="840" y2="118" stroke="#5d3e26" strokeWidth="2" />
      <line x1="0" y1="178" x2="840" y2="178" stroke="rgba(0,0,0,.14)" />
      <line x1="0" y1="244" x2="840" y2="244" stroke="rgba(0,0,0,.14)" />

      {/* crop row along the surface */}
      {Array.from({ length: 42 }).map((_, i) => {
        const x = 12 + i * 20;
        const h = 26 + ((i * 37) % 17);
        return (
          <g key={i} stroke="var(--leaf)" strokeWidth="2" strokeLinecap="round">
            <line x1={x} y1={118} x2={x} y2={118 - h} />
            <line x1={x} y1={118 - h * 0.55} x2={x - 6} y2={118 - h * 0.85} />
            <line x1={x} y1={118 - h * 0.4} x2={x + 6} y2={118 - h * 0.72} />
          </g>
        );
      })}

      {STAKES.map((s) => {
        const ready = status ? status[s.key] : false;
        return (
          <g
            key={s.key}
            onClick={() => router.push(s.href)}
            style={{ cursor: "pointer" }}
            tabIndex={0}
            role="link"
            aria-label={`${s.label} — ${ready ? "model loaded" : "model not loaded"}`}
            onKeyDown={(e) => {
              if (e.key === "Enter" || e.key === " ") router.push(s.href);
            }}
          >
            <line x1={s.x} y1={38} x2={s.x} y2={s.depth + 118} stroke="#2c2119" strokeWidth="3" />
            <polygon
              points={`${s.x},32 ${s.x + 68},46 ${s.x},60`}
              fill={ready ? "var(--marigold)" : "none"}
              stroke={ready ? "var(--marigold)" : "#2c2119"}
              strokeWidth="2"
            />
            <circle cx={s.x} cy={s.depth + 118} r="4" fill="#2c2119" />
            <text x={s.x + 8} y={78} fontSize="15" fontWeight="600" fill="var(--ink)">
              {s.label}
            </text>
            <text x={s.x + 8} y={95} fontSize="11.5" fill="#4a5b52">
              {s.sub}
            </text>
          </g>
        );
      })}
    </svg>
  );
}
