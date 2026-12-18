"""Unit tests verifying OpenAPI 3.1 contract quality and branded Swagger/ReDoc routes."""

from __future__ import annotations

from fastapi.testclient import TestClient

from finsight.api.main import app
from finsight.api.openapi import API_TITLE, API_VERSION, OPENAPI_TAGS

_HTTP_METHODS = {"get", "post", "put", "patch", "delete", "options", "head"}


def test_openapi_schema_metadata_security_and_operations() -> None:
    app.openapi_schema = None
    with TestClient(app) as client:
        response = client.get("/openapi.json")

    assert response.status_code == 200
    spec = response.json()

    assert spec["info"]["title"] == API_TITLE
    assert spec["info"]["version"] == API_VERSION
    assert "Educational" in spec["info"]["license"]["name"]
    assert "rockstarjun" in spec["info"]["contact"]["url"]
    assert spec["info"]["x-logo"]["url"] == "/docs/assets/favicon.svg"
    assert len(spec["servers"]) >= 2
    assert len(spec["x-tagGroups"]) == 3

    schemes = spec["components"]["securitySchemes"]
    assert schemes["BearerAuth"]["type"] == "http"
    assert schemes["BearerAuth"]["scheme"] == "bearer"
    assert schemes["ApiKeyAuth"]["type"] == "apiKey"
    assert schemes["ApiKeyAuth"]["in"] == "header"
    assert schemes["ApiKeyAuth"]["name"] == "X-API-Key"

    for schema_name in ("ErrorResponse", "QuotaExceededErrorResponse", "RateLimitErrorResponse"):
        assert schema_name in spec["components"]["schemas"]
    for header_name in (
        "X-Correlation-ID",
        "X-RateLimit-Limit",
        "X-RateLimit-Remaining",
        "Retry-After",
    ):
        assert header_name in spec["components"]["headers"]

    declared_tags = {tag["name"] for tag in OPENAPI_TAGS}
    paths = spec["paths"]
    for docs_path in (
        "/docs",
        "/redoc",
        "/docs/assets/swagger-theme.css",
        "/docs/assets/favicon.svg",
    ):
        assert docs_path not in paths

    seen_operation_ids: set[str] = set()
    for path, path_item in paths.items():
        if not path.startswith("/api/v1/"):
            continue
        for method, op in path_item.items():
            if method.lower() not in _HTTP_METHODS:
                continue
            tags = op.get("tags") or []
            assert tags, f"Missing tags on {method.upper()} {path}"
            assert "default" not in tags
            assert set(tags).issubset(declared_tags)
            assert op.get("summary"), f"Missing summary on {method.upper()} {path}"
            assert op.get("description"), f"Missing description on {method.upper()} {path}"
            op_id = op.get("operationId")
            assert op_id and op_id not in seen_operation_ids
            seen_operation_ids.add(op_id)

            param_headers = {
                p.get("name", "").lower()
                for p in op.get("parameters", [])
                if p.get("in") == "header"
            }
            assert "authorization" not in param_headers
            assert "x-api-key" not in param_headers

            responses = op.get("responses", {})
            if path == "/api/v1/health":
                assert op["security"] == []
                assert "X-Correlation-ID" in responses["200"]["headers"]
            elif path == "/api/v1/auth/login":
                assert op["security"] == []
                assert "X-Correlation-ID" in responses["200"]["headers"]
                assert {"401", "429", "503"}.issubset(responses.keys())
            else:
                assert {"BearerAuth": []} in op["security"]
                assert {"ApiKeyAuth": []} in op["security"]
                assert {"401", "403", "429", "503"}.issubset(responses.keys())
                success_codes = [c for c in responses if str(c).startswith("2")]
                assert success_codes
                for code in success_codes:
                    assert "X-Correlation-ID" in responses[code]["headers"]


def test_branded_swagger_redoc_and_assets_render() -> None:
    with TestClient(app) as client:
        docs_res = client.get("/docs")
        redoc_res = client.get("/redoc")
        css_res = client.get("/docs/assets/swagger-theme.css")
        svg_res = client.get("/docs/assets/favicon.svg")

    assert docs_res.status_code == 200
    assert "text/html" in docs_res.headers["content-type"]
    assert "SwaggerUIBundle" in docs_res.text
    assert "/docs/assets/swagger-theme.css" in docs_res.text
    assert "FinSight" in docs_res.text
    assert "persistAuthorization: true" in docs_res.text

    assert redoc_res.status_code == 200
    assert "text/html" in redoc_res.headers["content-type"]
    assert "Redoc.init" in redoc_res.text
    assert "FinSight" in redoc_res.text

    assert css_res.status_code == 200
    assert "text/css" in css_res.headers["content-type"]
    assert "#c3ed79" in css_res.text
    assert ".fs-topbar" in css_res.text

    assert svg_res.status_code == 200
    assert "image/svg+xml" in svg_res.headers["content-type"]
    assert "<svg" in svg_res.text
