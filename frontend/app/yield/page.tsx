"use client";

import { useEffect, useMemo, useState } from "react";
import { Field } from "@/components/Field";
import Banner from "@/components/Banner";
import Notice from "@/components/Notice";
import { ApiError, api } from "@/lib/api";
import type { YieldOptions, YieldPredictionResponse } from "@/types/predictions";

export default function YieldPage() {
  const [options, setOptions] = useState<YieldOptions | null>(null);
  const [loadError, setLoadError] = useState<string | null>(null);

  const [state, setState] = useState("");
  const [district, setDistrict] = useState("");
  const [season, setSeason] = useState("");
  const [crop, setCrop] = useState("");
  const [area, setArea] = useState(100);

  const [result, setResult] = useState<YieldPredictionResponse | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  useEffect(() => {
    api
      .yieldOptions()
      .then((o) => {
        setOptions(o);
        const firstState = o.states[0] ?? "";
        setState(firstState);
        setDistrict(o.state_district_map[firstState]?.[0] ?? "");
        setSeason(o.seasons[0] ?? "");
        setCrop(o.crops[0] ?? "");
      })
      .catch((e) =>
        setLoadError(e instanceof ApiError ? e.message : "Could not reach the prediction service."),
      );
  }, []);

  const districts = useMemo(
    () => (options && state ? options.state_district_map[state] ?? [] : []),
    [options, state],
  );

  function onStateChange(next: string) {
    setState(next);
    setDistrict(options?.state_district_map[next]?.[0] ?? "");
  }

  async function submit() {
    setBusy(true);
    setError(null);
    try {
      setResult(await api.predictYield({ state, district, season, crop, area }));
    } catch (e) {
      setResult(null);
      setError(e instanceof ApiError ? e.message : "Could not reach the prediction service.");
    } finally {
      setBusy(false);
    }
  }

  const refYear = options?.reference_year ?? 2015;

  return (
    <>
      <Banner
        photo="/yield.jpg"
        tag="District records"
        title="Yield prediction"
      >
        <p>District-level production records from 1997 to {refYear}, covering
          every Indian state. The model estimates tonnes per hectare for a crop
          in a season, then scales it by the area you plan to sow.</p>
      </Banner>

      <div className="wrap">

      {loadError && <Notice variant="error">{loadError}</Notice>}

      {options && (
        <>
          <div className="card">
        <div className="grid-2">
            <Field label="State">
              <select value={state} onChange={(e) => onStateChange(e.target.value)}>
                {options.states.map((s) => (
                  <option key={s}>{s}</option>
                ))}
              </select>
            </Field>
            <Field label="Crop">
              <select value={crop} onChange={(e) => setCrop(e.target.value)}>
                {options.crops.map((c) => (
                  <option key={c}>{c}</option>
                ))}
              </select>
            </Field>
            <Field label="District">
              <select value={district} onChange={(e) => setDistrict(e.target.value)}>
                {districts.map((d) => (
                  <option key={d}>{d}</option>
                ))}
              </select>
            </Field>
            <Field label="Season">
              <select value={season} onChange={(e) => setSeason(e.target.value)}>
                {options.seasons.map((s) => (
                  <option key={s}>{s}</option>
                ))}
              </select>
            </Field>
            <Field label="Area sown" unit="hectares">
              <input
                type="number"
                min={0.1}
                step="0.1"
                value={area}
                onChange={(e) => setArea(Number(e.target.value))}
              />
            </Field>
            </div>
          </div>

          <button className="btn" onClick={submit} disabled={busy || !district}>
            {busy ? "Estimating…" : "Estimate yield"}
          </button>
        </>
      )}

      {error && <Notice variant="error">{error}</Notice>}

      {result && (
        <div className="result">
          <div className="result-label">Expected yield</div>
          <div className="result-value">
            {result.yield_tonnes_per_hectare.toLocaleString("en-IN")}{" "}
            <span style={{ fontSize: "1rem", fontWeight: 400 }}>tonnes / hectare</span>
          </div>
          <div className="result-meta">
            Across {area.toLocaleString("en-IN")} hectares that comes to{" "}
            {result.estimated_production_tonnes.toLocaleString("en-IN")} tonnes.
          </div>
          <div className="result-meta">
            Estimated under growing conditions as recorded through{" "}
            {result.reference_year}. This is what the district has produced, not
            a forecast for a particular future season.
          </div>
          {result.typical_yield !== null && (
            <div className="result-meta">
              {district} has historically averaged{" "}
              <strong>{result.typical_yield.toLocaleString("en-IN")} t/ha</strong>{" "}
              for {crop}
              {(() => {
                const diff = result.yield_tonnes_per_hectare - result.typical_yield;
                const pct = (diff / result.typical_yield) * 100;
                if (Math.abs(pct) < 2)
                  return " — the model has landed essentially on that average.";
                return `, so this estimate is ${Math.abs(pct).toFixed(1)}% ${
                  diff > 0 ? "above" : "below"
                } it.`;
              })()}
            </div>
          )}
        </div>
      )}
      </div>
    </>
  );
}
