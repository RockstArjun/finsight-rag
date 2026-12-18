import http from "k6/http";
import { check, sleep } from "k6";
import { BASE_URL, resolveAuthHeaders } from "./common.js";

export const options = {
  scenarios: {
    agent_runs: {
      executor: "per-vu-iterations",
      vus: 2,
      iterations: 2,
      maxDuration: "90s",
    },
  },
  summaryTrendStats: ["min", "avg", "med", "p(90)", "p(95)", "p(99)", "max"],
  thresholds: {
    http_req_failed: ["rate<0.05"],
  },
};

export function setup() {
  return { headers: resolveAuthHeaders() };
}

export default function (data) {
  const idemKey = `k6-agent-${__VU}-${__ITER}-${Date.now()}`;
  const createRes = http.post(
    `${BASE_URL}/api/v1/agents/runs`,
    JSON.stringify({
      workflow: "research",
      query: "Summarize Apple services revenue performance from recent filings.",
      mode: "hybrid",
      top_k: 3,
      max_steps: 4,
      deadline_seconds: 45,
    }),
    { headers: { ...data.headers, "Idempotency-Key": idemKey } }
  );
  check(createRes, { "run accepted (202)": (r) => r.status === 202 });
  if (createRes.status !== 202) {
    return;
  }
  const run = createRes.json();
  for (let attempt = 0; attempt < 30; attempt++) {
    sleep(1);
    const pollRes = http.get(`${BASE_URL}/api/v1/agents/runs/${run.run_id}`, {
      headers: data.headers,
    });
    if (pollRes.status !== 200) {
      continue;
    }
    const snap = pollRes.json();
    if (snap && ["completed", "failed", "cancelled"].includes(snap.status)) {
      check(snap, {
        "reached terminal state": (s) => ["completed", "failed", "cancelled"].includes(s.status),
      });
      return;
    }
  }
}
