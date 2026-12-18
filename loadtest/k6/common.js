import http from "k6/http";
import { check } from "k6";

export const BASE_URL = (__ENV.BASE_URL || "http://host.docker.internal:8001").replace(/\/$/, "");

export function resolveAuthHeaders() {
  if (__ENV.AUTH_TOKEN) {
    return {
      "Content-Type": "application/json",
      Authorization: `Bearer ${__ENV.AUTH_TOKEN}`,
    };
  }
  if (__ENV.API_KEY) {
    return {
      "Content-Type": "application/json",
      "X-API-Key": __ENV.API_KEY,
    };
  }
  if (__ENV.AUTH_EMAIL && __ENV.AUTH_PASSWORD) {
    const res = http.post(
      `${BASE_URL}/api/v1/auth/login`,
      JSON.stringify({ email: __ENV.AUTH_EMAIL, password: __ENV.AUTH_PASSWORD }),
      { headers: { "Content-Type": "application/json" } }
    );
    check(res, { "login succeeded": (r) => r.status === 200 });
    const body = res.json();
    if (body && body.access_token) {
      return {
        "Content-Type": "application/json",
        Authorization: `Bearer ${body.access_token}`,
      };
    }
  }
  return { "Content-Type": "application/json" };
}
