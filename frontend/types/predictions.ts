/**
 * Mirrors the Pydantic schemas in backend/app/schemas/ and the metrics.json
 * files the training scripts write. If you change a shape here, change it
 * there too — that pairing is the whole point of the typed contract.
 */

export interface ModuleStatus {
  crop: boolean;
  disease: boolean;
  yield: boolean;
  price: boolean;
  versions?: { yield: string | null; price: string | null };
}

// --- crop ---

export interface CropPredictionRequest {
  N: number;
  P: number;
  K: number;
  temperature: number;
  humidity: number;
  ph: number;
  rainfall: number;
}

export interface CropAlternative {
  crop: string;
  confidence: number;
}

export interface CropPredictionResponse {
  crop: string;
  confidence: number | null;
  alternatives: CropAlternative[];
}

// --- disease ---

export interface DiseaseCandidate {
  disease: string;
  label: string;
  confidence: number;
}

export interface DiseasePredictionResponse {
  disease: string;
  crop: string;
  condition: string;
  confidence: number;
  margin: number;
  top_predictions: DiseaseCandidate[];
  vegetation_score: number;
  looks_like_plant: boolean;
  reliable: boolean;
  warning: string | null;
  gradcam_image: string | null;
}

// --- yield ---

export interface YieldOptions {
  states: string[];
  state_district_map: Record<string, string[]>;
  seasons: string[];
  crops: string[];
  reference_year: number;
}

export interface YieldPredictionRequest {
  state: string;
  district: string;
  season: string;
  crop: string;
  area: number;
}

export interface YieldPredictionResponse {
  yield_tonnes_per_hectare: number;
  estimated_production_tonnes: number;
  typical_yield: number | null;
  reference_year: number;
}

// --- price ---

export interface PriceOptions {
  states: string[];
  districts: string[];
  markets: string[];
  commodities: string[];
  uses_year: boolean;
  /** state -> district -> markets. Null until build_price_hierarchy.py runs. */
  state_district_market: Record<string, Record<string, string[]>> | null;
  /** market -> the commodities actually traded there. */
  market_commodities: Record<string, string[]> | null;
}

export interface PricePredictionRequest {
  state: string;
  district: string;
  market: string;
  commodity: string;
  month: number;
  day: number;
  year?: number;
}

export interface PricePredictionResponse {
  modal_price: number;
  typical_price: number | null;
  unit: string;
}

// --- metrics ---

export interface MetricProtocol {
  name: string;
  detail: string;
  why?: string;
}

/** One module's metrics.json, exactly as its train_v2.py wrote it. */
export interface ModuleMetrics {
  module: string;
  model: string;
  rows?: number;
  classes?: number;
  unit?: string;
  protocol: MetricProtocol;
  metrics: Record<string, number>;
  secondary?: { name: string; detail: string; metrics: Record<string, number> };
  comparison?: { random_split_r2?: number; note?: string };
  noise_robustness?: { noise: number; accuracy: number }[];
  confusions?: { actual: string; predicted: string; count: number }[];
  weakest_classes?: { class: string; f1: number }[];
  feature_importance?: { feature: string; importance: number }[];
  caveat?: string;
  trained_at?: string;
}

export type AllMetrics = Record<string, ModuleMetrics | null>;
