"use client";

import { useState } from "react";
import { Field } from "@/components/Field";
import Banner from "@/components/Banner";
import Notice from "@/components/Notice";
import { ApiError, api } from "@/lib/api";
import type { CropPredictionResponse } from "@/types/predictions";

const DEFAULTS = { N: 90, P: 42, K: 43, temperature: 21, humidity: 82, ph: 6.5, rainfall: 200 };

export default function CropPage() {
  const [form, setForm] = useState(DEFAULTS);
  const [result, setResult] = useState<CropPredictionResponse | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  const set = (key: keyof typeof DEFAULTS) => (e: React.ChangeEvent<HTMLInputElement>) =>
    setForm({ ...form, [key]: Number(e.target.value) });

  async function submit() {
    setBusy(true);
    setError(null);
    try {
      setResult(await api.predictCrop(form));
    } catch (e) {
      setResult(null);
      setError(e instanceof ApiError ? e.message : "Could not reach the prediction service.");
    } finally {
      setBusy(false);
    }
  }

  return (
    <>
      <Banner
        photo="/crop.jpg"
        tag="Soil and weather"
        title="Crop recommendation"
      >
        <p>Enter what a soil test and the local weather say. The model compares
          those seven readings against 2,200 records covering 22 crops and names
          the closest match.</p>
      </Banner>

      <div className="wrap">

      <div className="card">
        <div className="grid-2">
        <Field label="Nitrogen" unit="N">
          <input type="number" value={form.N} min={0} max={200} onChange={set("N")} />
        </Field>
        <Field label="Temperature" unit="°C">
          <input type="number" step="0.1" value={form.temperature} onChange={set("temperature")} />
        </Field>
        <Field label="Phosphorus" unit="P">
          <input type="number" value={form.P} min={0} max={200} onChange={set("P")} />
        </Field>
        <Field label="Humidity" unit="%">
          <input type="number" step="0.1" value={form.humidity} min={0} max={100} onChange={set("humidity")} />
        </Field>
        <Field label="Potassium" unit="K">
          <input type="number" value={form.K} min={0} max={200} onChange={set("K")} />
        </Field>
        <Field label="Rainfall" unit="mm">
          <input type="number" step="0.1" value={form.rainfall} min={0} onChange={set("rainfall")} />
        </Field>
        <Field label="Soil pH">
          <input type="number" step="0.1" value={form.ph} min={0} max={14} onChange={set("ph")} />
        </Field>
        </div>
      </div>

      <button className="btn" onClick={submit} disabled={busy}>
        {busy ? "Checking…" : "Recommend a crop"}
      </button>

      {error && <Notice variant="error">{error}</Notice>}

      {result && (
        <div className="result">
          <div className="result-label">Best match for these conditions</div>
          <div className="result-value" style={{ textTransform: "capitalize" }}>{result.crop}</div>
          {result.alternatives.length > 1 && (
            <div style={{ marginTop: "1.1rem" }}>
              <div className="result-label">Other crops that suit these readings</div>
              <ul className="figures" style={{ marginTop: "0.4rem" }}>
                {result.alternatives.slice(1).map((a) => (
                  <li key={a.crop}>
                    <span style={{ textTransform: "capitalize" }}>{a.crop}</span>
                    <span className="n">{a.confidence}%</span>
                  </li>
                ))}
              </ul>
            </div>
          )}

          {result.confidence !== null && (
            <div className="conf">
              <div className="conf-track">
                <div className="conf-fill" style={{ width: `${result.confidence}%` }} />
              </div>
              <div className="reference">
                {result.confidence}% of the model&apos;s trees chose this crop
              </div>
            </div>
          )}

          {result.alternatives.length > 0 && (
            <div className="alts">
              <div className="alts-head">Next closest matches</div>
              {result.alternatives.map((a) => (
                <div key={a.crop}>
                  <div className="alt-row">
                    <span>{a.crop}</span>
                    <span className="n">{a.confidence}%</span>
                  </div>
                  <div className="alt-bar">
                    <span style={{ width: `${a.confidence}%` }} />
                  </div>
                </div>
              ))}
            </div>
          )}
        </div>
      )}

      </div>
    </>
  );
}
