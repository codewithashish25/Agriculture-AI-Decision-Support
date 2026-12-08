"use client";

import { useEffect, useRef, useState } from "react";
import Banner from "@/components/Banner";
import Notice from "@/components/Notice";
import { ApiError, api } from "@/lib/api";
import type { DiseasePredictionResponse } from "@/types/predictions";

export default function DiseasePage() {
  const [file, setFile] = useState<File | null>(null);
  const [preview, setPreview] = useState<string | null>(null);
  const [result, setResult] = useState<DiseasePredictionResponse | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const [over, setOver] = useState(false);
  const [wipe, setWipe] = useState(55);

  const inputRef = useRef<HTMLInputElement>(null);
  const compareRef = useRef<HTMLDivElement>(null);
  const dragging = useRef(false);

  useEffect(() => {
    if (!file) return;
    const url = URL.createObjectURL(file);
    setPreview(url);
    return () => URL.revokeObjectURL(url);
  }, [file]);

  function accept(f: File | undefined) {
    if (!f) return;
    setFile(f);
    setResult(null);
    setError(null);
  }

  async function diagnose() {
    if (!file) return;
    setBusy(true);
    setError(null);
    try {
      setResult(await api.predictDisease(file));
      setWipe(55);
    } catch (e) {
      setResult(null);
      setError(e instanceof ApiError ? e.message : "Could not reach the prediction service.");
    } finally {
      setBusy(false);
    }
  }

  function moveWipe(clientX: number) {
    const box = compareRef.current?.getBoundingClientRect();
    if (!box) return;
    setWipe(Math.min(100, Math.max(0, ((clientX - box.left) / box.width) * 100)));
  }

  return (
    <>
      <Banner
        photo="/disease.jpg"
        tag="Leaf diagnosis"
        title="Disease detection"
      >
        <p>A MobileNetV2 network fine-tuned on 50,000 PlantVillage leaves across 38
          conditions. After the diagnosis you can drag across the photo to see the
          heatmap of where the network actually looked.</p>
      </Banner>

      <div className="wrap">

      <div className="two-col">
        <div>
          {!preview ? (
            <div
              className={`drop${over ? " over" : ""}`}
              onClick={() => inputRef.current?.click()}
              onDragOver={(e) => {
                e.preventDefault();
                setOver(true);
              }}
              onDragLeave={() => setOver(false)}
              onDrop={(e) => {
                e.preventDefault();
                setOver(false);
                accept(e.dataTransfer.files[0]);
              }}
              role="button"
              tabIndex={0}
              onKeyDown={(e) => e.key === "Enter" && inputRef.current?.click()}
            >
              <p>Drop a leaf photo here, or click to choose one.</p>
              <p style={{ marginTop: "0.4rem", fontSize: "0.82rem" }}>JPEG, PNG or WebP, up to 10 MB</p>
            </div>
          ) : result?.gradcam_image ? (
            <>
              <div
                className="compare"
                ref={compareRef}
                role="slider"
                tabIndex={0}
                aria-label="Reveal the heatmap of where the model looked"
                aria-valuemin={0}
                aria-valuemax={100}
                aria-valuenow={Math.round(wipe)}
                onPointerDown={(e) => {
                  dragging.current = true;
                  (e.currentTarget as HTMLElement).setPointerCapture?.(e.pointerId);
                  moveWipe(e.clientX);
                }}
                onPointerMove={(e) => dragging.current && moveWipe(e.clientX)}
                onPointerUp={() => (dragging.current = false)}
                onPointerCancel={() => (dragging.current = false)}
                onKeyDown={(e) => {
                  if (e.key === "ArrowLeft") setWipe((w) => Math.max(0, w - 4));
                  if (e.key === "ArrowRight") setWipe((w) => Math.min(100, w + 4));
                }}
              >
                {/* eslint-disable-next-line @next/next/no-img-element */}
                <img src={preview} alt="Leaf you uploaded" />
                {/* The overlay is the same shape as the photo, so revealing it
                    by clipping keeps the two exactly aligned. Resizing a
                    narrower wrapper (the previous approach) divided by the
                    slider position and broke at 0%. */}
                {/* eslint-disable-next-line @next/next/no-img-element */}
                <img
                  className="compare-overlay"
                  src={result.gradcam_image}
                  alt="Heatmap of the regions the model weighted most"
                  style={{ clipPath: `inset(0 ${100 - wipe}% 0 0)` }}
                />
                <span className="compare-tag" style={{ left: "0.6rem" }}>
                  What the model looked at
                </span>
                <div className="compare-handle" style={{ left: `${wipe}%` }} />
                <span className="compare-tag" style={{ right: "0.6rem" }}>
                  Your photo
                </span>
              </div>
              <label className="hint" style={{ display: "block", marginTop: "0.6rem" }}>
                Drag the line, or use this slider
                <input
                  type="range"
                  min={0}
                  max={100}
                  value={wipe}
                  onChange={(e) => setWipe(Number(e.target.value))}
                  style={{ width: "100%", marginTop: "0.3rem" }}
                />
              </label>
            </>
          ) : (
            // eslint-disable-next-line @next/next/no-img-element
            <img src={preview} alt="Leaf you uploaded" style={{ width: "100%", maxWidth: 480, border: "1px solid var(--rule)" }} />
          )}

          <input
            ref={inputRef}
            type="file"
            accept="image/jpeg,image/png,image/webp"
            hidden
            onChange={(e) => accept(e.target.files?.[0])}
          />

          {preview && (
            <div style={{ display: "flex", gap: "0.7rem", alignItems: "center" }}>
              <button className="btn" onClick={diagnose} disabled={busy}>
                {busy ? "Reading the leaf…" : result ? "Diagnose again" : "Diagnose"}
              </button>
              <button
                className="btn"
                style={{ background: "transparent", color: "var(--ink-soft)", padding: "0.66rem 0.4rem" }}
                onClick={() => {
                  setFile(null);
                  setPreview(null);
                  setResult(null);
                }}
              >
                Choose another photo
              </button>
            </div>
          )}
        </div>

        <div>
          {error && <Notice variant="error">{error}</Notice>}

          {result && !result.looks_like_plant && (
            <div className="rejected">
              <svg width="26" height="26" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.7" strokeLinecap="round">
                <circle cx="12" cy="12" r="9" /><path d="M12 8v5" /><path d="M12 16.2v.1" />
              </svg>
              <div>
                <strong>{result.warning}</strong>
                <p className="caption" style={{ marginTop: "0.4rem" }}>
                  The network only knows 38 leaf conditions and has no way to
                  answer &quot;none of these&quot;, so a diagnosis here would be
                  noise. A vegetation check caught it before that happened.
                </p>
                <details className="reveal">
                  <summary>Show what it would have said anyway</summary>
                  <ul className="figures" style={{ marginTop: "0.5rem" }}>
                    {result.top_predictions.map((t) => (
                      <li key={t.disease}>
                        <span>{t.label}</span>
                        <span className="n">{t.confidence}%</span>
                      </li>
                    ))}
                  </ul>
                  <p className="caption" style={{ marginTop: "0.6rem" }}>
                    Plant-matter score {result.vegetation_score} — anything under
                    0.12 is rejected.
                  </p>
                </details>
              </div>
            </div>
          )}

          {result && result.looks_like_plant && (
            <>
              {result.warning && <Notice>{result.warning}</Notice>}

              <div
                className={`result${result.reliable ? "" : " result-muted"}`}
                style={{ marginTop: result.warning ? "1.2rem" : 0 }}
              >
                <div className="result-label">{result.crop}</div>
                <div className="result-value">{result.condition || "healthy"}</div>
                <div className="conf">
                  <div className="conf-track">
                    <div className="conf-fill" style={{ width: `${result.confidence}%` }} />
                  </div>
                </div>
                <div className="result-meta">
                  {result.confidence}% confidence, {result.margin} points clear of
                  the next class
                </div>

                {result.top_predictions.length > 1 && (
                  <>
                    <div className="result-label" style={{ marginTop: "1.1rem" }}>
                      What else it considered
                    </div>
                    <ul className="figures" style={{ marginTop: "0.3rem" }}>
                      {result.top_predictions.slice(1).map((t) => (
                        <li key={t.disease}>
                          <span>{t.label}</span>
                          <span className="n">{t.confidence}%</span>
                        </li>
                      ))}
                    </ul>
                  </>
                )}
              </div>
            </>
          )}

          <p className="caption" style={{ marginTop: result ? "1.4rem" : 0 }}>
            Two limits worth knowing. The training images were single leaves on
            plain backgrounds, so a cluttered field photo reads less reliably —
            the studio-to-field gap. And the network knows 38 classes with no way
            to answer &quot;none of these&quot;, so every photo is forced into one
            of them. A vegetation check rejects images with no plant matter in
            them, but it cannot tell you that a plant outside those 14 crops is
            outside them: photograph wheat and you will get a confident answer
            about maize.
          </p>
        </div>
      </div>
      </div>
    </>
  );
}
