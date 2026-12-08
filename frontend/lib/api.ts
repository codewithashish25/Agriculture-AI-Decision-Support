import type {
  CropPredictionRequest,
  CropPredictionResponse,
  DiseasePredictionResponse,
  ModuleStatus,
  PriceOptions,
  PricePredictionRequest,
  PricePredictionResponse,
  YieldOptions,
  YieldPredictionRequest,
  YieldPredictionResponse,
  AllMetrics,
} from "@/types/predictions";

const BASE = process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000";

/** Thrown for any non-2xx response, carrying FastAPI's `detail` message. */
export class ApiError extends Error {
  status: number;
  constructor(status: number, message: string) {
    super(message);
    this.status = status;
  }
}

async function handle<T>(res: Response): Promise<T> {
  if (!res.ok) {
    let detail = `Request failed (${res.status})`;
    try {
      const body = await res.json();
      if (typeof body.detail === "string") {
        detail = body.detail;
      } else if (Array.isArray(body.detail)) {
        // FastAPI validation errors arrive as a list of field problems.
        // Unpacking them turns "Request failed (422)" into something that
        // actually says which field the API rejected.
        detail = body.detail
          .map((e: { loc?: (string | number)[]; msg?: string }) => {
            const field = e.loc?.filter((p) => p !== "body").join(".");
            return field ? `${field}: ${e.msg}` : e.msg;
          })
          .filter(Boolean)
          .join("; ");
        if (detail) detail = `The server rejected the request — ${detail}`;
      }
    } catch {
      /* non-JSON error body */
    }
    throw new ApiError(res.status, detail);
  }
  return res.json() as Promise<T>;
}

async function post<TReq, TRes>(path: string, body: TReq): Promise<TRes> {
  const res = await fetch(`${BASE}${path}`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(body),
  });
  return handle<TRes>(res);
}

async function get<T>(path: string): Promise<T> {
  return handle<T>(await fetch(`${BASE}${path}`, { cache: "no-store" }));
}

export const api = {
  status: () => get<ModuleStatus>("/status"),

  metrics: () => get<AllMetrics>("/metrics"),

  predictCrop: (req: CropPredictionRequest) =>
    post<CropPredictionRequest, CropPredictionResponse>("/predict/crop", req),

  predictDisease: async (file: File): Promise<DiseasePredictionResponse> => {
    const form = new FormData();
    form.append("file", file);
    const res = await fetch(`${BASE}/predict/disease`, { method: "POST", body: form });
    return handle<DiseasePredictionResponse>(res);
  },

  yieldOptions: () => get<YieldOptions>("/options/yield"),
  predictYield: (req: YieldPredictionRequest) =>
    post<YieldPredictionRequest, YieldPredictionResponse>("/predict/yield", req),

  priceOptions: () => get<PriceOptions>("/options/price"),
  predictPrice: (req: PricePredictionRequest) =>
    post<PricePredictionRequest, PricePredictionResponse>("/predict/price", req),
};
