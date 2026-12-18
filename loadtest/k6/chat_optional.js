import http from "k6/http";
import { check } from "k6";
import { BASE_URL, resolveAuthHeaders } from "./common.js";

export const options = {
  scenarios: {
    chat_optional: {
      executor: "per-vu-iterations",
      vus: 1,
      iterations: 2,
      maxDuration: "90s",
    },
  },
  summaryTrendStats: ["min", "avg", "med", "p(90)", "p(95)", "p(99)", "max"],
};

export function setup() {
  return { headers: resolveAuthHeaders() };
}

export default function (data) {
  const res = http.post(
    `${BASE_URL}/api/v1/gateway/chat/stream`,
    JSON.stringify({
      query: "What drove Apple revenue growth in fiscal 2024?",
      provider_id: __ENV.PROVIDER_ID || "ollama",
      model_id: __ENV.MODEL_ID || "gemma4:12b-mlx",
      mode: "hybrid",
      top_k: 4,
      max_output_tokens: 250,
      deadline_seconds: 45,
    }),
    { headers: data.headers, timeout: "60s" }
  );
  check(res, {
    "chat stream returned 200": (r) => r.status === 200,
    "SSE body received": (r) => typeof r.body === "string" && r.body.includes("data:"),
  });
}
