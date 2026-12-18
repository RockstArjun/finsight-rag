"""Single-source-of-truth FinSight Obsidian theme loader and live workbook renderer."""

from __future__ import annotations

import html
import json
from functools import lru_cache
from pathlib import Path
from typing import Any


def resolve_theme_path() -> Path:
    """Locate `configs/theme.json` across local workspace and container layouts."""
    candidate = Path(__file__).resolve().parents[3] / "configs" / "theme.json"
    if candidate.is_file():
        return candidate
    container_path = Path("/app/configs/theme.json")
    if container_path.is_file():
        return container_path
    cwd_path = Path.cwd() / "configs" / "theme.json"
    if cwd_path.is_file():
        return cwd_path
    raise FileNotFoundError(f"Could not locate configs/theme.json (checked {candidate})")


@lru_cache(maxsize=1)
def _load_theme_cached(path_str: str) -> dict[str, Any]:
    with Path(path_str).open("r", encoding="utf-8") as handle:
        data = json.load(handle)
    if not isinstance(data, dict):
        raise ValueError("configs/theme.json must contain a JSON object")
    return data


def load_theme_tokens() -> dict[str, Any]:
    """Load canonical FinSight Obsidian theme tokens from `configs/theme.json`."""
    return _load_theme_cached(str(resolve_theme_path()))


def _css_pairs(tokens: dict[str, Any]) -> list[tuple[str, str]]:
    meta = tokens["meta"]
    colors = tokens["colors"]
    http = colors["http"]
    typo = tokens["typography"]
    radii = tokens["radii"]
    shadows = tokens["shadows"]

    return [
        ("color-scheme", str(meta["colorScheme"])),
        # Base frontend semantic tokens
        ("--bg", colors["bg"]),
        ("--surface", colors["surface"]),
        ("--surface-elevated", colors["surfaceElevated"]),
        ("--surface-input", colors["surfaceInput"]),
        ("--border", colors["border"]),
        ("--border-hover", colors["borderHover"]),
        ("--ink", colors["ink"]),
        ("--ink-secondary", colors["inkSecondary"]),
        ("--ink-muted", colors["inkMuted"]),
        ("--accent", colors["accent"]),
        ("--accent-soft", colors["accentSoft"]),
        ("--accent-border", colors["accentBorder"]),
        ("--warn-bg", colors["warnBg"]),
        ("--warn-border", colors["warnBorder"]),
        ("--warn-ink", colors["warnInk"]),
        # Shared `--fs-*` aliases for backend portals, Swagger UI, ReDoc & frontend
        ("--fs-bg", colors["bg"]),
        ("--fs-bg-deep", colors["bgDeep"]),
        ("--fs-sidebar", colors["sidebar"]),
        ("--fs-surface", colors["surface"]),
        ("--fs-surface-elevated", colors["surfaceElevated"]),
        ("--fs-surface-input", colors["surfaceInput"]),
        ("--fs-surface-hover", colors["surfaceHover"]),
        ("--fs-border", colors["border"]),
        ("--fs-border-hover", colors["borderHover"]),
        ("--fs-border-active", colors["borderActive"]),
        ("--fs-ink", colors["ink"]),
        ("--fs-ink-secondary", colors["inkSecondary"]),
        ("--fs-ink-muted", colors["inkMuted"]),
        ("--fs-accent", colors["accent"]),
        ("--fs-accent-hover", colors["accentHover"]),
        ("--fs-accent-soft", colors["accentSoft"]),
        ("--fs-accent-border", colors["accentBorder"]),
        ("--fs-accent-ink", colors["accentInk"]),
        ("--fs-success", colors["success"]),
        ("--fs-success-soft", colors["successSoft"]),
        ("--fs-warning", colors["warning"]),
        ("--fs-warning-soft", colors["warningSoft"]),
        ("--fs-danger", colors["danger"]),
        ("--fs-danger-soft", colors["dangerSoft"]),
        ("--fs-info", colors["info"]),
        ("--fs-info-soft", colors["infoSoft"]),
        ("--fs-get", http["get"]),
        ("--fs-get-soft", http["getSoft"]),
        ("--fs-post", http["post"]),
        ("--fs-post-soft", http["postSoft"]),
        ("--fs-put", http["put"]),
        ("--fs-put-soft", http["putSoft"]),
        ("--fs-delete", http["delete"]),
        ("--fs-delete-soft", http["deleteSoft"]),
        ("--fs-font-sans", typo["fontSans"]),
        ("--fs-font-display", typo["fontDisplay"]),
        ("--fs-font-mono", typo["fontMono"]),
        ("--fs-base-size", typo["baseSize"]),
        ("--fs-radius-sm", radii["sm"]),
        ("--fs-radius-md", radii["md"]),
        ("--fs-radius-lg", radii["lg"]),
        ("--fs-radius-xl", radii["xl"]),
        ("--fs-radius-pill", radii["pill"]),
        ("--fs-shadow-modal", shadows["modal"]),
        ("--fs-shadow-card", shadows["card"]),
    ]


def render_css_variables(tokens: dict[str, Any] | None = None) -> str:
    """Emit Google Fonts import + `:root` CSS custom properties shared across apps."""
    resolved = tokens if tokens is not None else load_theme_tokens()
    fonts_url = resolved["typography"]["googleFontsUrl"]
    lines = [
        "/* Generated from configs/theme.json — run `npm run theme:sync` after edits. */",
        f"@import url('{fonts_url}');",
        "",
        ":root {",
    ]
    for prop, value in _css_pairs(resolved):
        lines.append(f"  {prop}: {value};")
    lines.append("}")
    return "\n".join(lines)


def render_favicon_svg(tokens: dict[str, Any] | None = None) -> str:
    """Render FinSight monogram SVG using canonical theme tokens."""
    resolved = tokens if tokens is not None else load_theme_tokens()
    colors = resolved["colors"]
    return "\n".join(
        [
            '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 36 36" fill="none">',
            (
                f'  <rect x="1" y="1" width="34" height="34" rx="9" '
                f'fill="{colors["bg"]}" stroke="{colors["border"]}" stroke-width="2" />'
            ),
            (
                '  <path d="M10 10h16v4.2H14.6v3.6h9.2v4.1h-9.2V26H10V10z" '
                f'fill="{colors["accent"]}" />'
            ),
            f'  <circle cx="24.5" cy="24" r="2.2" fill="{colors["accent"]}" opacity="0.85" />',
            "</svg>",
        ]
    )


def render_redoc_theme(tokens: dict[str, Any] | None = None) -> dict[str, Any]:
    """Return a ReDoc theme configuration object driven by `configs/theme.json`."""
    resolved = tokens if tokens is not None else load_theme_tokens()
    colors = resolved["colors"]
    http = colors["http"]
    typo = resolved["typography"]
    return {
        "colors": {
            "primary": {"main": colors["accent"]},
            "text": {"primary": colors["ink"], "secondary": colors["inkSecondary"]},
            "http": {
                "get": http["get"],
                "post": http["post"],
                "put": http["put"],
                "delete": http["delete"],
            },
            "responses": {
                "success": {"color": colors["success"], "backgroundColor": colors["successSoft"]},
                "error": {"color": colors["danger"], "backgroundColor": colors["dangerSoft"]},
            },
        },
        "typography": {
            "fontSize": typo["baseSize"],
            "fontFamily": typo["fontSans"],
            "headings": {"fontFamily": typo["fontDisplay"], "fontWeight": "700"},
            "code": {
                "fontFamily": typo["fontMono"],
                "color": colors["accent"],
                "backgroundColor": colors["surfaceInput"],
            },
        },
        "sidebar": {
            "backgroundColor": colors["sidebar"],
            "textColor": colors["inkSecondary"],
            "activeTextColor": colors["accent"],
        },
        "rightPanel": {
            "backgroundColor": colors["bgDeep"],
            "textColor": colors["ink"],
        },
    }


def _swatch_card(name: str, css_var: str, value: str, role: str) -> str:
    esc_name = html.escape(name)
    esc_var = html.escape(css_var)
    esc_val = html.escape(value)
    esc_role = html.escape(role)
    return f"""
      <div class="wb-swatch">
        <div class="wb-swatch-chip" style="background: {esc_val};"></div>
        <div class="wb-swatch-meta">
          <div class="wb-swatch-title">{esc_name}</div>
          <code>{esc_var}</code>
          <span class="wb-swatch-hex">{esc_val}</span>
          <p>{esc_role}</p>
        </div>
      </div>
    """.strip()


def render_theme_workbook_html(
    topbar_html: str,
    tokens: dict[str, Any] | None = None,
) -> str:
    """Render the interactive FinSight Obsidian Theme Workbook page served at `/docs/theme`."""
    resolved = tokens if tokens is not None else load_theme_tokens()
    meta = resolved["meta"]
    colors = resolved["colors"]
    http = colors["http"]
    typo = resolved["typography"]
    radii = resolved["radii"]

    surface_swatches = [
        ("Obsidian Canvas", "--bg / --fs-bg", colors["bg"], "Primary application backdrop"),
        ("Deep Code Panel", "--fs-bg-deep", colors["bgDeep"], "Code blocks & right ReDoc panel"),
        ("Sidebar Surface", "--fs-sidebar", colors["sidebar"], "Navigation rail & sticky drawers"),
        ("Card Surface", "--surface", colors["surface"], "Primary panels & schema containers"),
        ("Elevated Surface", "--surface-elevated", colors["surfaceElevated"], "Hover & active states"),
        ("Input Surface", "--surface-input", colors["surfaceInput"], "Form inputs & nested rows"),
        ("Hairline Border", "--border", colors["border"], "1px structural card dividers"),
        ("Border Hover", "--border-hover", colors["borderHover"], "Focused inputs & active borders"),
    ]
    brand_swatches = [
        ("Sage Lime Accent", "--accent", colors["accent"], "Primary CTA, active highlights, POST"),
        ("Accent Hover", "--fs-accent-hover", colors["accentHover"], "Interactive CTA hover state"),
        ("Accent Wash", "--accent-soft", colors["accentSoft"], "Selected badge & Authorize tint"),
        ("Accent Border", "--accent-border", colors["accentBorder"], "Active chip & focus ring"),
        ("Primary Ink", "--ink", colors["ink"], "Headings & high-contrast body text"),
        ("Secondary Ink", "--ink-secondary", colors["inkSecondary"], "Prose descriptions & labels"),
        ("Muted Ink", "--ink-muted", colors["inkMuted"], "Monospace metadata & captions"),
        ("Semantic Success / GET", "--fs-success", colors["success"], "Healthy status & HTTP GET"),
        ("Semantic Warning / PUT", "--fs-warning", colors["warning"], "Pending alerts & HTTP PUT"),
        ("Semantic Danger / DELETE", "--fs-danger", colors["danger"], "Errors & HTTP DELETE"),
    ]

    surface_html = "\n".join(_swatch_card(*item) for item in surface_swatches)
    brand_html = "\n".join(_swatch_card(*item) for item in brand_swatches)

    token_rows = "\n".join(
        f"<tr><td><code>{html.escape(prop)}</code></td><td><code>{html.escape(val)}</code></td></tr>"
        for prop, val in _css_pairs(resolved)
        if prop != "color-scheme"
    )

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>FinSight Theme Workbook — {html.escape(meta["name"])}</title>
  <link rel="icon" type="image/svg+xml" href="/docs/assets/favicon.svg" />
  <link rel="stylesheet" href="/docs/assets/swagger-theme.css" />
  <style>
    .wb-wrap {{
      max-width: 1440px;
      margin: 0 auto;
      padding: 28px 24px 72px;
    }}
    .wb-hero {{
      background: linear-gradient(180deg, var(--fs-surface-elevated) 0%, var(--fs-surface) 100%);
      border: 1px solid var(--fs-border);
      border-radius: var(--fs-radius-xl);
      padding: 32px;
      margin-bottom: 24px;
    }}
    .wb-eyebrow {{
      font-family: var(--fs-font-mono);
      font-size: 11px;
      letter-spacing: 0.1em;
      text-transform: uppercase;
      color: var(--fs-accent);
      margin: 0 0 10px;
    }}
    .wb-hero h1 {{
      font-family: var(--fs-font-display);
      font-size: 36px;
      font-weight: 800;
      letter-spacing: -0.03em;
      margin: 0 0 12px;
      color: var(--fs-ink);
    }}
    .wb-hero p {{
      color: var(--fs-ink-secondary);
      max-width: 78ch;
      line-height: 1.65;
      margin: 0 0 18px;
    }}
    .wb-meta-row {{
      display: flex;
      flex-wrap: wrap;
      gap: 10px;
    }}
    .wb-pill {{
      font-family: var(--fs-font-mono);
      font-size: 12px;
      padding: 5px 12px;
      border-radius: var(--fs-radius-pill);
      background: var(--fs-surface-input);
      border: 1px solid var(--fs-border);
      color: var(--fs-ink-secondary);
    }}
    .wb-section {{
      background: var(--fs-surface);
      border: 1px solid var(--fs-border);
      border-radius: var(--fs-radius-xl);
      padding: 24px;
      margin-bottom: 20px;
    }}
    .wb-section h2 {{
      font-family: var(--fs-font-display);
      font-size: 20px;
      font-weight: 700;
      margin: 0 0 6px;
      color: var(--fs-ink);
    }}
    .wb-section-sub {{
      color: var(--fs-ink-muted);
      margin: 0 0 18px;
      font-size: 13.5px;
    }}
    .wb-grid {{
      display: grid;
      grid-template-columns: repeat(auto-fill, minmax(240px, 1fr));
      gap: 12px;
    }}
    .wb-swatch {{
      background: var(--fs-surface-input);
      border: 1px solid var(--fs-border);
      border-radius: var(--fs-radius-lg);
      overflow: hidden;
    }}
    .wb-swatch-chip {{
      height: 54px;
      border-bottom: 1px solid var(--fs-border);
    }}
    .wb-swatch-meta {{
      padding: 12px 14px;
    }}
    .wb-swatch-title {{
      font-family: var(--fs-font-display);
      font-weight: 700;
      font-size: 14px;
      color: var(--fs-ink);
      margin-bottom: 6px;
    }}
    .wb-swatch-meta code {{
      display: inline-block;
      font-family: var(--fs-font-mono);
      font-size: 11.5px;
      color: var(--fs-accent);
      background: var(--fs-surface);
      border: 1px solid var(--fs-border);
      border-radius: 5px;
      padding: 2px 6px;
      margin-right: 6px;
    }}
    .wb-swatch-hex {{
      font-family: var(--fs-font-mono);
      font-size: 11.5px;
      color: var(--fs-ink-muted);
    }}
    .wb-swatch-meta p {{
      color: var(--fs-ink-secondary);
      font-size: 12.5px;
      margin: 8px 0 0;
      line-height: 1.45;
    }}
    .wb-type-grid {{
      display: grid;
      grid-template-columns: repeat(auto-fit, minmax(280px, 1fr));
      gap: 14px;
    }}
    .wb-type-card {{
      background: var(--fs-surface-input);
      border: 1px solid var(--fs-border);
      border-radius: var(--fs-radius-lg);
      padding: 16px 18px;
    }}
    .wb-type-label {{
      font-family: var(--fs-font-mono);
      font-size: 11px;
      color: var(--fs-accent);
      text-transform: uppercase;
      letter-spacing: 0.06em;
      margin-bottom: 8px;
    }}
    .wb-demo-row {{
      display: flex;
      flex-wrap: wrap;
      align-items: center;
      gap: 10px;
    }}
    .wb-method {{
      font-family: var(--fs-font-mono);
      font-size: 12px;
      font-weight: 600;
      padding: 6px 12px;
      border-radius: var(--fs-radius-sm);
      border: 1px solid transparent;
    }}
    .wb-btn-primary {{
      background: var(--fs-accent);
      color: var(--fs-bg);
      border: 1px solid var(--fs-accent);
      border-radius: var(--fs-radius-md);
      padding: 9px 16px;
      font-weight: 600;
      font-size: 13.5px;
    }}
    .wb-btn-secondary {{
      background: var(--fs-accent-soft);
      color: var(--fs-accent);
      border: 1px solid var(--fs-accent-border);
      border-radius: var(--fs-radius-md);
      padding: 9px 16px;
      font-weight: 600;
      font-size: 13.5px;
    }}
    .wb-btn-ghost {{
      background: var(--fs-surface-elevated);
      color: var(--fs-ink);
      border: 1px solid var(--fs-border);
      border-radius: var(--fs-radius-md);
      padding: 9px 16px;
      font-weight: 600;
      font-size: 13.5px;
    }}
    .wb-table {{
      width: 100%;
      border-collapse: collapse;
      font-size: 13px;
    }}
    .wb-table th {{
      text-align: left;
      padding: 10px 14px;
      background: var(--fs-surface-elevated);
      border-bottom: 1px solid var(--fs-border);
      color: var(--fs-ink);
      font-family: var(--fs-font-mono);
      font-size: 11px;
      text-transform: uppercase;
      letter-spacing: 0.05em;
    }}
    .wb-table td {{
      padding: 9px 14px;
      border-bottom: 1px solid var(--fs-border);
      color: var(--fs-ink-secondary);
      font-family: var(--fs-font-mono);
      font-size: 12.5px;
    }}
    .wb-table td:first-child code {{
      color: var(--fs-accent);
    }}
  </style>
</head>
<body>
  {topbar_html}
  <main class="wb-wrap">
    <section class="wb-hero">
      <p class="wb-eyebrow">FINSIGHT DESIGN SYSTEM &middot; SHARED WORKBOOK v{html.escape(meta["version"])}</p>
      <h1>{html.escape(meta["name"])}</h1>
      <p>
        Single source of truth generated from <code>configs/theme.json</code> and shared uniformly
        across the React Workbench (<code>web/src/theme/tokens.css</code>), FastAPI Swagger UI
        (<code>/docs</code>), ReDoc (<code>/redoc</code>), and SVG brand assets.
      </p>
      <div class="wb-meta-row">
        <span class="wb-pill">Source: configs/theme.json</span>
        <span class="wb-pill">Sync Command: npm run theme:sync</span>
        <span class="wb-pill">Base Size: {html.escape(typo["baseSize"])}</span>
        <span class="wb-pill">Radii: {html.escape(radii["sm"])} / {html.escape(radii["md"])} / {html.escape(radii["xl"])}</span>
      </div>
    </section>

    <section class="wb-section">
      <h2>Surfaces &amp; Borders</h2>
      <p class="wb-section-sub">Layered obsidian canvas elevations for analytical workspaces and API reference panels.</p>
      <div class="wb-grid">
        {surface_html}
      </div>
    </section>

    <section class="wb-section">
      <h2>Accent, Typography Ink &amp; Semantic Tokens</h2>
      <p class="wb-section-sub">High-contrast typography paired with institutional sage-lime accents and status semantics.</p>
      <div class="wb-grid">
        {brand_html}
      </div>
    </section>

    <section class="wb-section">
      <h2>Typography Scale</h2>
      <p class="wb-section-sub">Three-font stack separating geometric display headers, dense prose, and tabular financial identifiers.</p>
      <div class="wb-type-grid">
        <div class="wb-type-card">
          <div class="wb-type-label">Display &middot; Manrope</div>
          <div style="font-family: var(--fs-font-display); font-size: 24px; font-weight: 800; letter-spacing: -0.02em;">
            Institutional Evidence First.
          </div>
          <p style="color: var(--fs-ink-muted); font-size: 12px; margin: 8px 0 0;"><code>--fs-font-display</code></p>
        </div>
        <div class="wb-type-card">
          <div class="wb-type-label">Body &amp; Controls &middot; DM Sans</div>
          <div style="font-family: var(--fs-font-sans); font-size: 15px; line-height: 1.6; color: var(--fs-ink-secondary);">
            Compare FY2024 gross margin expansion across public SEC 10-K filings and private tenant memos.
          </div>
          <p style="color: var(--fs-ink-muted); font-size: 12px; margin: 8px 0 0;"><code>--fs-font-sans</code></p>
        </div>
        <div class="wb-type-card">
          <div class="wb-type-label">Code &amp; Telemetry &middot; DM Mono</div>
          <div style="font-family: var(--fs-font-mono); font-size: 13px; color: var(--fs-accent);">
            POST /api/v1/retrieval/search &middot; 11,712 chunks
          </div>
          <p style="color: var(--fs-ink-muted); font-size: 12px; margin: 8px 0 0;"><code>--fs-font-mono</code></p>
        </div>
      </div>
    </section>

    <section class="wb-section">
      <h2>HTTP Badges &amp; Interactive Controls</h2>
      <p class="wb-section-sub">Consistent action hierarchy across React forms, Swagger UI try-it-out, and ReDoc panels.</p>
      <div class="wb-demo-row">
        <span class="wb-method" style="background: {html.escape(http["getSoft"])}; color: {html.escape(http["get"])}; border-color: rgba(52,211,153,0.35);">GET</span>
        <span class="wb-method" style="background: {html.escape(http["postSoft"])}; color: {html.escape(http["post"])}; border-color: rgba(195,237,121,0.4);">POST</span>
        <span class="wb-method" style="background: {html.escape(http["putSoft"])}; color: {html.escape(http["put"])}; border-color: rgba(251,191,36,0.35);">PUT</span>
        <span class="wb-method" style="background: {html.escape(http["deleteSoft"])}; color: {html.escape(http["delete"])}; border-color: rgba(248,113,113,0.35);">DELETE</span>
        <button type="button" class="wb-btn-primary">Execute Run</button>
        <button type="button" class="wb-btn-secondary">Authorize</button>
        <button type="button" class="wb-btn-ghost">Inspect Trace</button>
      </div>
    </section>

    <section class="wb-section">
      <h2>All CSS Custom Properties</h2>
      <p class="wb-section-sub">Complete generated variable reference emitted to both <code>web/src/theme/tokens.css</code> and <code>/docs/assets/swagger-theme.css</code>.</p>
      <table class="wb-table">
        <thead>
          <tr>
            <th>Variable</th>
            <th>Resolved Token Value</th>
          </tr>
        </thead>
        <tbody>
          {token_rows}
        </tbody>
      </table>
    </section>
  </main>
</body>
</html>
"""


def render_readme_hero_svg(tokens: dict[str, Any] | None = None) -> str:
    """Render a 1200x280 FinSight Obsidian hero banner SVG for README.md."""
    resolved = tokens if tokens is not None else load_theme_tokens()
    meta = resolved["meta"]
    colors = resolved["colors"]
    typo = resolved["typography"]

    bg = html.escape(colors["bg"], quote=True)
    surface = html.escape(colors["surface"], quote=True)
    elevated = html.escape(colors["surfaceElevated"], quote=True)
    surface_input = html.escape(colors["surfaceInput"], quote=True)
    border = html.escape(colors["border"], quote=True)
    ink = html.escape(colors["ink"], quote=True)
    ink_sec = html.escape(colors["inkSecondary"], quote=True)
    ink_muted = html.escape(colors["inkMuted"], quote=True)
    accent = html.escape(colors["accent"], quote=True)
    accent_soft = html.escape(colors["accentSoft"], quote=True)
    accent_border = html.escape(colors["accentBorder"], quote=True)
    version = html.escape(str(meta["version"]), quote=True)
    font_display = "Manrope, -apple-system, BlinkMacSystemFont, Segoe UI, sans-serif"
    font_sans = "DM Sans, -apple-system, BlinkMacSystemFont, Segoe UI, sans-serif"
    font_mono = "DM Mono, ui-monospace, SFMono-Regular, Menlo, monospace"
    _ = typo

    pills = [
        ("01 Retrieval &amp; Eval", 48, 174),
        ("02 AI Gateway", 232, 140),
        ("03 Agent Runtime", 382, 162),
        ("04 Enterprise RBAC", 554, 172),
        ("05 Observability", 736, 158),
        ("06 Prod Infra &amp; IaC", 904, 184),
    ]
    pill_nodes = "\n".join(
        f"""  <g transform="translate({x}, 212)">
    <rect x="0" y="0" width="{w}" height="34" rx="8" fill="{surface_input}" stroke="{border}" stroke-width="1"/>
    <circle cx="16" cy="17" r="3.5" fill="{accent}"/>
    <text x="28" y="21.5" fill="{ink_sec}" font-family="{font_mono}" font-size="12.5" font-weight="500">{label}</text>
  </g>"""
        for label, x, w in pills
    )

    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1200 280" width="100%" role="img" aria-label="FinSight Institutional Financial Research Intelligence Platform">
  <defs>
    <linearGradient id="fs-hero-bg" x1="0" y1="0" x2="1" y2="1">
      <stop offset="0%" stop-color="{bg}"/>
      <stop offset="55%" stop-color="{surface}"/>
      <stop offset="100%" stop-color="{elevated}"/>
    </linearGradient>
    <radialGradient id="fs-hero-glow" cx="0.88" cy="0.18" r="0.52">
      <stop offset="0%" stop-color="{accent}" stop-opacity="0.18"/>
      <stop offset="65%" stop-color="{accent}" stop-opacity="0.03"/>
      <stop offset="100%" stop-color="{accent}" stop-opacity="0"/>
    </radialGradient>
  </defs>
  <rect x="1" y="1" width="1198" height="278" rx="18" fill="url(#fs-hero-bg)" stroke="{border}" stroke-width="2"/>
  <rect x="1" y="1" width="1198" height="278" rx="18" fill="url(#fs-hero-glow)"/>

  <!-- Subtle architectural grid lines -->
  <path d="M48 188 H1152" stroke="{border}" stroke-width="1" opacity="0.75"/>

  <!-- Application icon monogram (synced with favicon.svg) -->
  <g transform="translate(48, 42) scale(2.15)">
    <rect x="1" y="1" width="34" height="34" rx="9" fill="{bg}" stroke="{accent_border}" stroke-width="1.5"/>
    <path d="M10 10h16v4.2H14.6v3.6h9.2v4.1h-9.2V26H10V10z" fill="{accent}"/>
    <circle cx="24.5" cy="24" r="2.2" fill="{accent}" opacity="0.88"/>
  </g>

  <!-- Title, version badge & subtitle -->
  <text x="150" y="76" fill="{ink}" font-family="{font_display}" font-size="38" font-weight="800" letter-spacing="-0.8">FinSight</text>
  <g transform="translate(322, 49)">
    <rect x="0" y="0" width="152" height="28" rx="14" fill="{accent_soft}" stroke="{accent_border}" stroke-width="1"/>
    <text x="76" y="18.5" text-anchor="middle" fill="{accent}" font-family="{font_mono}" font-size="12" font-weight="500">OBSIDIAN · v{version}</text>
  </g>

  <text x="150" y="109" fill="{ink_sec}" font-family="{font_sans}" font-size="17" font-weight="500">Institutional Financial Research Intelligence Platform</text>
  <text x="150" y="136" fill="{ink_muted}" font-family="{font_mono}" font-size="13">Evidence-First Hybrid RAG  ·  Multi-Provider SSE Gateway  ·  Controlled Agents  ·  Tenant RBAC  ·  OTel Observability  ·  Cloud IaC</text>

  <!-- Live badge on top right -->
  <g transform="translate(972, 46)">
    <rect x="0" y="0" width="180" height="34" rx="10" fill="{surface_input}" stroke="{border}" stroke-width="1"/>
    <circle cx="18" cy="17" r="4" fill="{html.escape(colors["success"], quote=True)}"/>
    <text x="31" y="21.5" fill="{ink}" font-family="{font_mono}" font-size="12">6 / 6 MODULES READY</text>
  </g>

  <!-- Six module status pills -->
{pill_nodes}
</svg>"""


def render_readme_palette_svg(tokens: dict[str, Any] | None = None) -> str:
    """Render a 1200x116 FinSight Obsidian color palette strip SVG for README.md."""
    resolved = tokens if tokens is not None else load_theme_tokens()
    colors = resolved["colors"]
    http = colors["http"]

    bg = html.escape(colors["bg"], quote=True)
    surface = html.escape(colors["surface"], quote=True)
    border = html.escape(colors["border"], quote=True)
    ink = html.escape(colors["ink"], quote=True)
    ink_muted = html.escape(colors["inkMuted"], quote=True)
    font_sans = "DM Sans, -apple-system, BlinkMacSystemFont, Segoe UI, sans-serif"
    font_mono = "DM Mono, ui-monospace, SFMono-Regular, Menlo, monospace"

    swatches = [
        ("Obsidian", colors["bg"]),
        ("Surface", colors["surface"]),
        ("Border", colors["border"]),
        ("Ivory Ink", colors["ink"]),
        ("Sage Lime", colors["accent"]),
        ("GET / OK", http["get"]),
        ("PUT / Warn", http["put"]),
        ("DELETE / Err", http["delete"]),
    ]

    cards = []
    start_x = 18
    step = 146
    for idx, (label, hex_val) in enumerate(swatches):
        x = start_x + idx * step
        esc_label = html.escape(label)
        esc_hex = html.escape(hex_val, quote=True)
        cards.append(
            f"""  <g transform="translate({x}, 16)">
    <rect x="0" y="0" width="136" height="84" rx="10" fill="{surface}" stroke="{border}" stroke-width="1"/>
    <rect x="8" y="8" width="120" height="32" rx="6" fill="{esc_hex}" stroke="{border}" stroke-width="1"/>
    <text x="10" y="57" fill="{ink}" font-family="{font_sans}" font-size="12" font-weight="600">{esc_label}</text>
    <text x="10" y="73" fill="{ink_muted}" font-family="{font_mono}" font-size="11">{esc_hex}</text>
  </g>"""
        )

    cards_markup = "\n".join(cards)
    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1200 116" width="100%" role="img" aria-label="FinSight Obsidian Color Palette">
  <rect x="1" y="1" width="1198" height="114" rx="14" fill="{bg}" stroke="{border}" stroke-width="2"/>
{cards_markup}
</svg>"""

