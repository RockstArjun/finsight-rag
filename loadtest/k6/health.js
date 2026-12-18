import http from "k6/http";
import { check } from "k6";
import { BASE_URL } from "./common.js";

export const options = {
  scenarios: {
    health_check: {
      executor: "constant-vus",
      vus: 10,
      duration: "15s",
    },
  },
  summaryTrendStats: ["min", "avg", "med", "p(90)", "p(95)", "p(99)", "max"],
  thresholds: {
    http_req_failed: ["rate<0.01"],
    http_req_duration: ["p(95)<500"],
  },
};

export default function () {
  const res = http.get(`${BASE_URL}/api/v1/health`);
  check(res, {
    "status is 200": (r) => r.status === 200,
    "status ok": (r) => {
      const data = r.json();
      return data && data.status === "ok";
    },
  });
}
