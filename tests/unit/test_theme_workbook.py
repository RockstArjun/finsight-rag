"""Tests for the shared FinSight Obsidian theme workbook and frontend/backend token sync."""

from __future__ import annotations

import xml.etree.ElementTree as ET
from pathlib import Path

from fastapi.testclient import TestClient

from finsight.api.main import app
from finsight.api.theme import (
    load_theme_tokens,
    render_css_variables,
    render_favicon_svg,
    render_readme_hero_svg,
    render_readme_palette_svg,
    render_redoc_theme,
)

REPO_ROOT = Path(__file__).resolve().parents[2]


def test_canonical_theme_tokens_and_redoc_structure() -> None:
    tokens = load_theme_tokens()
    assert tokens["meta"]["name"] == "FinSight Obsidian"
    assert tokens["meta"]["colorScheme"] == "dark"
    assert tokens["colors"]["bg"] == "#101211"
    assert tokens["colors"]["accent"] == "#c3ed79"
    assert set(tokens["colors"]["http"].keys()) >= {"get", "post", "put", "delete"}
    assert set(tokens["radii"].keys()) >= {"sm", "md", "lg", "xl", "pill"}

    redoc_theme = render_redoc_theme(tokens)
    assert redoc_theme["colors"]["primary"]["main"] == tokens["colors"]["accent"]
    assert redoc_theme["sidebar"]["backgroundColor"] == tokens["colors"]["sidebar"]


def test_frontend_theme_assets_stay_synced_with_backend() -> None:
    tokens = load_theme_tokens()
    tokens_css = REPO_ROOT / "web" / "src" / "theme" / "tokens.css"
    favicon_svg = REPO_ROOT / "web" / "public" / "favicon.svg"
    hero_svg = REPO_ROOT / "docs" / "assets" / "readme-hero.svg"
    palette_svg = REPO_ROOT / "docs" / "assets" / "theme-strip.svg"

    assert tokens_css.is_file(), "Run `npm run theme:sync` to generate web/src/theme/tokens.css"
    assert favicon_svg.is_file(), "Run `npm run theme:sync` to generate web/public/favicon.svg"
    assert hero_svg.is_file(), "Run `npm run theme:sync` to generate docs/assets/readme-hero.svg"
    assert palette_svg.is_file(), "Run `npm run theme:sync` to generate docs/assets/theme-strip.svg"

    assert tokens_css.read_text(encoding="utf-8") == render_css_variables(tokens) + "\n"
    assert favicon_svg.read_text(encoding="utf-8") == render_favicon_svg(tokens) + "\n"
    assert hero_svg.read_text(encoding="utf-8") == render_readme_hero_svg(tokens) + "\n"
    assert palette_svg.read_text(encoding="utf-8") == render_readme_palette_svg(tokens) + "\n"

    for svg_path in (favicon_svg, hero_svg, palette_svg):
        ET.fromstring(svg_path.read_text(encoding="utf-8"))


def test_theme_workbook_route_renders_and_is_excluded_from_openapi() -> None:
    app.openapi_schema = None
    with TestClient(app) as client:
        res = client.get("/docs/theme")
        spec = client.get("/openapi.json").json()

    assert res.status_code == 200
    assert "text/html" in res.headers["content-type"]
    assert "FinSight Obsidian" in res.text
    assert "--fs-accent" in res.text
    assert "#c3ed79" in res.text
    assert "/docs/theme" not in spec["paths"]
