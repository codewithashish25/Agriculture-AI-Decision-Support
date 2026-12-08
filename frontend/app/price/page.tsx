"use client";

import { useEffect, useMemo, useState } from "react";
import Banner from "@/components/Banner";
import Combobox from "@/components/Combobox";
import { Field } from "@/components/Field";
import Notice from "@/components/Notice";
import { ApiError, api } from "@/lib/api";
import type { PriceOptions, PricePredictionResponse } from "@/types/predictions";

export default function PricePage() {
  const [options, setOptions] = useState<PriceOptions | null>(null);
  const [loadError, setLoadError] = useState<string | null>(null);

  const [state, setState] = useState("");
  const [district, setDistrict] = useState("");
  const [market, setMarket] = useState("");
  const [commodity, setCommodity] = useState("");
  const [year, setYear] = useState(new Date().getFullYear());
  const [month, setMonth] = useState(6);
  const [day, setDay] = useState(15);

  const [result, setResult] = useState<PricePredictionResponse | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  useEffect(() => {
    api
      .priceOptions()
      .then((o) => {
        setOptions(o);
        const s = o.states[0] ?? "";
        setState(s);
        const districts = o.state_district_market?.[s];
        const d = districts ? Object.keys(districts).sort()[0] ?? "" : o.districts[0] ?? "";
        setDistrict(d);
        const markets = districts?.[d];
        const m = markets ? markets[0] ?? "" : o.markets[0] ?? "";
        setMarket(m);
        const traded = o.market_commodities?.[m];
        setCommodity(traded?.[0] ?? o.commodities[0] ?? "");
      })
      .catch((e) =>
        setLoadError(e instanceof ApiError ? e.message : "Could not reach the prediction service."),
      );
  }, []);

  // With the hierarchy file present each list narrows the next one, so a
  // Telangana mandi can no longer be paired with an Andaman district.
  const cascading = Boolean(options?.state_district_market);

  const districts = useMemo(() => {
    if (!options?.state_district_market || !state) return options?.districts ?? [];
    return Object.keys(options.state_district_market[state] ?? {}).sort();
  }, [options, state]);

  const markets = useMemo(() => {
    if (!options?.state_district_market || !state || !district) return options?.markets ?? [];
    return options.state_district_market[state]?.[district] ?? [];
  }, [options, state, district]);

  const commodities = useMemo(() => {
    const traded = options?.market_commodities?.[market];
    return traded?.length ? traded : options?.commodities ?? [];
  }, [options, market]);

  function pickState(next: string) {
    setState(next);
    const d = options?.state_district_market
      ? Object.keys(options.state_district_market[next] ?? {}).sort()[0] ?? ""
      : district;
    setDistrict(d);
    pickDistrict(d, next);
  }

  function pickDistrict(next: string, forState = state) {
    setDistrict(next);
    const m = options?.state_district_market
      ? options.state_district_market[forState]?.[next]?.[0] ?? ""
      : market;
    setMarket(m);
    pickMarket(m);
  }

  function pickMarket(next: string) {
    setMarket(next);
    const traded = options?.market_commodities?.[next];
    if (traded?.length && !traded.includes(commodity)) setCommodity(traded[0]);
  }

  async function submit() {
    setBusy(true);
    setError(null);
    try {
      setResult(await api.predictPrice({ state, district, market, commodity, month, day, year }));
    } catch (e) {
      setResult(null);
      setError(e instanceof ApiError ? e.message : "Could not reach the prediction service.");
    } finally {
      setBusy(false);
    }
  }

  return (
    <>
      <Banner photo="/price.jpg" tag="Mandi prices" title="Market price">
        <p>
          Four years of daily Agmarknet records — 4.1 million rows across 15
          commodities. Pick a mandi and a date to see the modal price the model
          expects there.
        </p>
      </Banner>

      <div className="wrap">
        {loadError && <Notice variant="error">{loadError}</Notice>}

        {options && (
          <>
            <div className="card">
              <div className="grid-2">
                <Field label="State">
                  {cascading ? (
                    <select value={state} onChange={(e) => pickState(e.target.value)}>
                      {options.states.map((s) => (
                        <option key={s}>{s}</option>
                      ))}
                    </select>
                  ) : (
                    <Combobox id="state" options={options.states} value={state} onChange={setState} />
                  )}
                </Field>

                <Field label="District">
                  {cascading ? (
                    <select value={district} onChange={(e) => pickDistrict(e.target.value)}>
                      {districts.map((d) => (
                        <option key={d}>{d}</option>
                      ))}
                    </select>
                  ) : (
                    <Combobox id="district" options={districts} value={district} onChange={setDistrict} />
                  )}
                </Field>

                <Field label="Market">
                  {cascading && markets.length <= 60 ? (
                    <select value={market} onChange={(e) => pickMarket(e.target.value)}>
                      {markets.map((m) => (
                        <option key={m}>{m}</option>
                      ))}
                    </select>
                  ) : (
                    <Combobox id="market" options={markets} value={market} onChange={pickMarket} />
                  )}
                </Field>

                <Field label="Commodity">
                  <select value={commodity} onChange={(e) => setCommodity(e.target.value)}>
                    {commodities.map((c) => (
                      <option key={c}>{c}</option>
                    ))}
                  </select>
                </Field>

                {options.uses_year && (
                  <Field label="Year">
                    <input
                      type="number"
                      min={2020}
                      max={2035}
                      value={year}
                      onChange={(e) => setYear(Number(e.target.value))}
                    />
                  </Field>
                )}

                <Field label="Month">
                  <input
                    type="number"
                    min={1}
                    max={12}
                    value={month}
                    onChange={(e) => setMonth(Number(e.target.value))}
                  />
                </Field>

                <Field label="Day">
                  <input
                    type="number"
                    min={1}
                    max={31}
                    value={day}
                    onChange={(e) => setDay(Number(e.target.value))}
                  />
                </Field>
              </div>
            </div>

            <p className="hint" style={{ marginTop: "0.8rem" }}>
              {cascading
                ? `${markets.length} ${
                    markets.length === 1 ? "market" : "markets"
                  } in ${district}, and the commodity list shows only what that mandi actually trades.`
                : `${options.markets.length.toLocaleString(
                    "en-IN",
                  )} markets are searchable — start typing to filter.`}
            </p>

            <button className="btn" onClick={submit} disabled={busy || !market}>
              {busy ? "Checking…" : "Estimate price"}
            </button>
          </>
        )}

        {error && <Notice variant="error">{error}</Notice>}

        {result && (
          <div className="result">
            <div className="result-label">Expected modal price</div>
            <div className="result-value">
              ₹{result.modal_price.toLocaleString("en-IN", { minimumFractionDigits: 2 })}{" "}
              <span style={{ fontSize: "1rem", fontWeight: 400 }}>per quintal</span>
            </div>
            {result.typical_price !== null && (
              <div className="result-meta">
                {market} usually sits around ₹
                {result.typical_price.toLocaleString("en-IN")} for {commodity} — this
                estimate is{" "}
                {result.modal_price > result.typical_price ? "above" : "below"} that.
              </div>
            )}
            <div className="result-meta">
              Prices move on demand shocks, festivals and transport that this model
              never sees — treat it as a reference point, not a quote.
            </div>
          </div>
        )}
      </div>
    </>
  );
}
