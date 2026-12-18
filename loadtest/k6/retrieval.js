import http from "k6/http";
import { check, sleep } from "k6";
import { BASE_URL, resolveAuthHeaders } from "./common.js";

const QUERIES = [
  { query: "Apple services revenue growth fiscal 2024", mode: "hybrid" },
  { query: "Microsoft cloud gross margin percentage", mode: "dense" },
  { query: "Apple risk factors supply chain concentration", mode: "sparse" },
  { query: "Microsoft Azure capital expenditures", mode: "hybrid" },
];

export const options = {
  scenarios: {
    retrieval_load: {
      executor: "ramping-vus",
      startVUs: 2,
      stages: [
        { duration: "5s", target: 6 },
        { duration: "15s", target: 6 },
        { duration: "5s", target: 0 },
      ],
    },
  },
  summaryTrendStats: ["min", "avg", "med", "p(90)", "p(95)", "p(99)", "max"],
  thresholds: {
    http_req_failed: ["rate<0.01"],
    http_req_duration: ["p(95)<3000"],
  },
};

export function setup() {
  return { headers: resolveAuthHeaders() };
}

export default function (data) {
  const item = QUERIES[(__VU + __ITER) % QUERIES.length];
  const res = http.post(
    `${BASE_URL}/api/v1/retrieval/search`,
    JSON.stringify({ query: item.query, mode: item.mode, top_k: 5, candidate_k: 24 }),
    { headers: data.headers }
  );
  check(res, {
    "status is 200": (r) => r.status === 200,
    "returns results": (r) => {
      const body = r.json();
      return body && Array.isArray(body.results) && body.results.length > 0;
    },
  });
  sleep(0.2);
}
