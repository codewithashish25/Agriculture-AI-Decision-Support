"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import Banner from "@/components/Banner";
import { Icons, type IconName } from "@/components/Icons";
import Notice from "@/components/Notice";
import { api } from "@/lib/api";
import type { AllMetrics, ModuleStatus } from "@/types/predictions";

const MODULES: {
  id: keyof ModuleStatus;
  href: string;
  icon: IconName;
  title: string;
  blurb: string;
}[] = [
  { id: "crop", href: "/crop", icon: "crop", title: "Crop recommendation", blurb: "Soil nutrients and weather in, the best-suited crop out." },
  { id: "disease", href: "/disease", icon: "disease", title: "Disease detection", blurb: "Photograph a leaf and see what is wrong with it." },
  { id: "yield", href: "/yield", icon: "yield", title: "Yield prediction", blurb: "Expected tonnes per hectare for a district and season." },
  { id: "price", href: "/price", icon: "price", title: "Market price", blurb: "What a commodity should fetch at a given mandi." },
];

const HEADLINE: Record<string, { label: string; key: string; pct?: boolean }> = {
  crop: { label: "Crop recommendation", key: "accuracy", pct: true },
  disease: { label: "Disease detection", key: "accuracy", pct: true },
  yield: { label: "Yield prediction", key: "r2" },
  price: { label: "Market price", key: "r2" },
};

export default function HomePage() {
  const [status, setStatus] = useState<ModuleStatus | null>(null);
  const [metrics, setMetrics] = useState<AllMetrics | null>(null);
  const [offline, setOffline] = useState(false);

  useEffect(() => {
    api.status().then(setStatus).catch(() => setOffline(true));
    api.metrics().then(setMetrics).catch(() => undefined);
  }, []);

  const rows = metrics
    ? Object.entries(HEADLINE)
        .map(([id, spec]) => {
          const m = metrics[id];
          const value = m?.metrics?.[spec.key];
          if (!m || value === undefined) return null;
          return {
            id,
            label: spec.label,
            protocol: m.protocol.name.toLowerCase(),
            display: spec.pct ? `${(value * 100).toFixed(2)}%` : value.toFixed(3),
            metric: spec.pct ? "accuracy" : "R²",
          };
        })
        .filter((r): r is NonNullable<typeof r> => r !== null)
    : [];

  return (
    <>
      <Banner
        photo="/hero.jpg"
        tag="Mini-project"
        title="Four models, one view of the field"
      >
        <p>
          What to plant, what is wrong with the leaf, how much the season will
          yield, and what it will fetch at the mandi — each answered by a model
          trained on real Indian agricultural data.
        </p>
      </Banner>

      <div className="wrap">
        <div className="tiles">
          {MODULES.map((m) => {
            const ready = status ? status[m.id] : false;
            return (
              <Link key={m.id} href={m.href} className="tile">
                <span className="tile-icon">{Icons[m.icon]}</span>
                <h3>{m.title}</h3>
                <p>{m.blurb}</p>
                <span className={`tile-state ${ready ? "on" : "off"}`}>
                  {ready ? "Model loaded" : "Not loaded"}
                </span>
              </Link>
            );
          })}
        </div>

        {offline && (
          <Notice variant="error">
            Can&apos;t reach the prediction service at{" "}
            {process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000"}. Start
            the backend with <code>uvicorn app.main:app --port 8000</code> and
            reload.
          </Notice>
        )}

        <hr className="section-rule" />

        <h2>How the models perform</h2>
        {rows.length > 0 ? (
          <>
            <ul className="figures">
              {rows.map((r) => (
                <li key={r.id}>
                  <span>
                    {r.label} — {r.metric}, {r.protocol}
                  </span>
                  <span className="n">{r.display}</span>
                </li>
              ))}
            </ul>
            <p className="caption" style={{ marginTop: "0.8rem" }}>
              Each figure is read from the file its training run wrote, and each
              is measured on data the model never saw.{" "}
              <Link href="/methodology">The methodology page</Link> shows the
              protocol behind every one.
            </p>
          </>
        ) : (
          <p className="caption">
            No evaluation results recorded yet. Run the train_v2.py script for
            each module — every run writes a metrics.json this page reads.
          </p>
        )}

        <hr className="section-rule" />

        <h2>What it does not do yet</h2>
        <p>
          Price prediction is the weakest of the four, and deliberately so —
          mandi prices move on demand shocks, festivals and transport
          disruptions that the dataset never sees. Disease detection was trained
          on plain-background images and loses accuracy on cluttered field
          photos. Both limits are documented rather than hidden. A multilingual
          chatbot, voice input, offline use and a mobile build are the next
          pieces.
        </p>
      </div>
    </>
  );
}
