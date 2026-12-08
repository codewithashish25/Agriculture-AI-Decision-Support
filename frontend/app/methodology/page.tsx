"use client";

import { useEffect, useState } from "react";
import Banner from "@/components/Banner";
import Notice from "@/components/Notice";
import { api } from "@/lib/api";
import type { AllMetrics, ModuleMetrics } from "@/types/predictions";

const TITLES: Record<string, string> = {
  crop: "Crop recommendation",
  disease: "Disease detection",
  yield: "Yield prediction",
  price: "Market price",
};

function formatMetric(key: string, value: number): string {
  if (key.includes("accuracy") || key.includes("f1")) {
    return key.endsWith("_std") ? `± ${(value * 100).toFixed(2)}` : `${(value * 100).toFixed(2)}%`;
  }
  if (key === "r2") return value.toFixed(3);
  return value.toLocaleString("en-IN");
}

const LABELS: Record<string, string> = {
  r2: "R²",
  rmse: "RMSE",
  mae: "Mean absolute error",
  accuracy: "Accuracy",
  accuracy_std: "Spread across folds",
  macro_f1: "Macro F1",
};

function ModuleCard({ id, m }: { id: string; m: ModuleMetrics }) {
  return (
    <section style={{ marginBottom: "2.6rem" }}>
      <h2>{TITLES[id] ?? m.module}</h2>
      <p className="caption" style={{ marginTop: "0.35rem" }}>
        {m.model}
        {m.rows ? ` · ${m.rows.toLocaleString("en-IN")} records` : ""}
        {m.classes ? ` · ${m.classes} classes` : ""}
      </p>

      <ul className="figures" style={{ marginTop: "1rem" }}>
        {Object.entries(m.metrics).map(([k, v]) => (
          <li key={k}>
            <span>{LABELS[k] ?? k}</span>
            <span className="n">{formatMetric(k, v)}</span>
          </li>
        ))}
      </ul>

      <div className="protocol">
        <strong>{m.protocol.name}</strong>
        <p style={{ margin: "0.3rem 0 0" }}>{m.protocol.detail}</p>
        {m.protocol.why && (
          <p style={{ margin: "0.4rem 0 0", color: "var(--ink-soft)" }}>{m.protocol.why}</p>
        )}
      </div>

      {m.secondary && (
        <div className="protocol">
          <strong>{m.secondary.name}</strong>
          <p style={{ margin: "0.3rem 0 0" }}>{m.secondary.detail}</p>
          <ul className="figures" style={{ marginTop: "0.6rem" }}>
            {Object.entries(m.secondary.metrics).map(([k, v]) => (
              <li key={k}>
                <span>{LABELS[k] ?? k}</span>
                <span className="n">{formatMetric(k, v)}</span>
              </li>
            ))}
          </ul>
        </div>
      )}

      {m.comparison?.random_split_r2 !== undefined && (
        <Notice>
          Under a random split the same model scores R²{" "}
          {m.comparison.random_split_r2.toFixed(3)}. That is the higher, easier
          number — it lets the model train on days either side of the ones it is
          tested on. The figure above is the one that describes real use.
        </Notice>
      )}

      {m.noise_robustness && m.noise_robustness.length > 0 && (
        <>
          <h3 style={{ marginTop: "1.4rem" }}>Accuracy as inputs get noisier</h3>
          <p className="caption" style={{ marginTop: "0.3rem" }}>
            Soil kits and weather stations are imprecise, so noise is added in
            proportion to each reading&apos;s natural spread.
          </p>
          <ul className="figures" style={{ marginTop: "0.6rem" }}>
            {m.noise_robustness.map((n) => (
              <li key={n.noise}>
                <span>± {Math.round(n.noise * 100)}% noise on every input</span>
                <span className="n">{(n.accuracy * 100).toFixed(2)}%</span>
              </li>
            ))}
          </ul>
        </>
      )}

      {m.feature_importance && m.feature_importance.length > 0 && (
        <>
          <h3 style={{ marginTop: "1.4rem" }}>What the model leans on</h3>
          <ul className="figures" style={{ marginTop: "0.6rem" }}>
            {m.feature_importance.slice(0, 6).map((f) => (
              <li key={f.feature}>
                <span>{f.feature}</span>
                <span className="n">
                  <span
                    className="bar"
                    style={{ width: `${Math.max(2, f.importance * 90)}px` }}
                  />
                  {f.importance.toFixed(3)}
                </span>
              </li>
            ))}
          </ul>
        </>
      )}

      {m.weakest_classes && m.weakest_classes.length > 0 && (
        <>
          <h3 style={{ marginTop: "1.4rem" }}>Weakest classes</h3>
          <ul className="figures" style={{ marginTop: "0.6rem" }}>
            {m.weakest_classes.map((c) => (
              <li key={c.class}>
                <span>{c.class.replace(/_/g, " ")}</span>
                <span className="n">F1 {c.f1.toFixed(3)}</span>
              </li>
            ))}
          </ul>
        </>
      )}

      {m.caveat && <p className="caption" style={{ marginTop: "1.1rem" }}>{m.caveat}</p>}
    </section>
  );
}

export default function MethodologyPage() {
  const [metrics, setMetrics] = useState<AllMetrics | null>(null);
  const [error, setError] = useState(false);

  useEffect(() => {
    api.metrics().then(setMetrics).catch(() => setError(true));
  }, []);

  const missing = metrics
    ? Object.entries(metrics).filter(([, v]) => v === null).map(([k]) => TITLES[k] ?? k)
    : [];

  return (
    <>
      <Banner
        tag="Validation"
        title="How these numbers were measured"
      >
        <p>Every figure on this page is read from the file its training run
          wrote. None of them are typed in by hand, and each is shown next to
          the protocol that produced it — because an accuracy score without its
          validation method doesn&apos;t say anything.</p>
      </Banner>

      <div className="wrap">

      {error && (
        <Notice variant="error">
          Can&apos;t reach the prediction service. Start the backend and reload.
        </Notice>
      )}

      {metrics &&
        Object.entries(metrics)
          .filter(([, v]) => v !== null)
          .map(([id, v]) => <ModuleCard key={id} id={id} m={v as ModuleMetrics} />)}

      {missing.length > 0 && (
        <Notice>
          No results recorded yet for {missing.join(", ")}. Run the matching
          train_v2.py script — it writes a metrics.json the moment it finishes,
          and this page picks it up.
        </Notice>
      )}
      </div>
    </>
  );
}
