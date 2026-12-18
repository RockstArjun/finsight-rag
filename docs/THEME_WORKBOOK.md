# FinSight Obsidian — Shared Theme Workbook

`FinSight Obsidian` (`v2.0.0`) is the unified design system powering **both** the React Workbench (`web/`) and the backend FastAPI Developer Portals (`/docs`, `/redoc`, `/docs/theme`).

---

## 1. Architecture (Single Source of Truth)

```text
configs/theme.json  (Canonical color, typography, radii, and shadow tokens)
   ├── Backend runtime (src/finsight/api/theme.py)
   │     ├── Swagger UI stylesheet (/docs/assets/swagger-theme.css)
   │     ├── ReDoc dark theme JSON (/redoc)
   │     ├── Brand favicon SVG (/docs/assets/favicon.svg)
   │     └── Interactive Theme Workbook (/docs/theme)
   └── Sync CLI (scripts/sync_theme.py / npm run theme:sync)
         ├── web/src/theme/tokens.css     (imported by web/src/styles.css)
         ├── web/public/favicon.svg       (referenced by web/index.html & README.md)
         ├── docs/assets/readme-hero.svg  (hero banner for README.md)
         └── docs/assets/theme-strip.svg  (palette showcase strip for README.md)
```

Drift between [configs/theme.json](../configs/theme.json) and the generated frontend files is guarded automatically in CI/unit tests by [tests/unit/test_theme_workbook.py](../tests/unit/test_theme_workbook.py).

---

## 2. Color System

### Surfaces & Structural Borders

| Token | CSS Variables | Value | Usage |
|---|---|---|---|
| Canvas Background | `--bg`, `--fs-bg` | `#101211` | Primary viewport background |
| Deep Code Background | `--fs-bg-deep` | `#0b0d0c` | Code highlights & ReDoc right panel |
| Sidebar Rail | `--fs-sidebar` | `#111312` | Fixed navigation rail |
| Card Surface | `--surface`, `--fs-surface` | `#161917` | Panels, modals, Swagger opblock body |
| Elevated Surface | `--surface-elevated`, `--fs-surface-elevated` | `#1c201d` | Active nav items, section headers |
| Input Surface | `--surface-input`, `--fs-surface-input` | `#111412` | Text inputs, selects, nested rows |
| Hover Surface | `--fs-surface-hover` | `#232825` | Button & list item hover |
| Hairline Border | `--border`, `--fs-border` | `#282e2a` | 1px dividers and card strokes |
| Border Hover | `--border-hover`, `--fs-border-hover` | `#3e4841` | Interactive control hover borders |
| Border Active | `--fs-border-active` | `#2f382e` | Selected navigation outlines |

### Ink, Brand Accent & Semantics

| Token | CSS Variables | Value | Usage |
|---|---|---|---|
| Primary Ink | `--ink`, `--fs-ink` | `#eceee9` | Headings, values, active text |
| Secondary Ink | `--ink-secondary`, `--fs-ink-secondary` | `#c5cbc4` | Body prose, labels, table cells |
| Muted Ink | `--ink-muted`, `--fs-ink-muted` | `#8b938d` | Eyebrows, monospace captions |
| Sage Lime Accent | `--accent`, `--fs-accent` | `#c3ed79` | Primary CTA, focus marks, active accents |
| Accent Hover | `--fs-accent-hover` | `#d2f58d` | Primary CTA hover |
| Accent Wash | `--accent-soft`, `--fs-accent-soft` | `#1d2418` | Tinted active chips & Authorize button |
| Accent Border | `--accent-border`, `--fs-accent-border` | `#6f8a46` | Active chip border & input focus |
| Accent Ink | `--fs-accent-ink` | `#daf0b4` | Active navigation label text |
| Warning Banner Bg | `--warn-bg` | `#211b17` | Alert / diagnostic banner backdrop |
| Warning Banner Border | `--warn-border` | `#574235` | Alert banner stroke |
| Warning Banner Ink | `--warn-ink` | `#e5b794` | Alert banner text |
| Success | `--fs-success` | `#34d399` | Connected readiness, `2xx`, HTTP `GET` |
| Warning | `--fs-warning` | `#fbbf24` | Elevated thresholds, HTTP `PUT` |
| Danger | `--fs-danger` | `#f87171` | Auth/quota failures, HTTP `DELETE` |
| Info | `--fs-info` | `#60a5fa` | Informational diagnostics |

### HTTP Method Semantics

| Method | Foreground (`--fs-<method>`) | Soft Fill (`--fs-<method>-soft`) |
|---|---|---|
| `GET` | `#34d399` | `rgba(52, 211, 153, 0.12)` |
| `POST` | `#c3ed79` | `rgba(195, 237, 121, 0.14)` |
| `PUT` | `#fbbf24` | `rgba(251, 191, 36, 0.14)` |
| `DELETE` | `#f87171` | `rgba(248, 113, 113, 0.14)` |

---

## 3. Typography, Radii & Elevation

- **Display Font (`--fs-font-display`):** `Manrope` (`500`, `600`, `700`, `800`)
- **UI & Prose (`--fs-font-sans`):** `DM Sans` (`14px` base size)
- **Code & Telemetry (`--fs-font-mono`):** `DM Mono` (`400`, `500`)
- **Radii:** `--fs-radius-sm: 6px`, `--fs-radius-md: 8px`, `--fs-radius-lg: 10px`, `--fs-radius-xl: 14px`, `--fs-radius-pill: 999px`
- **Shadows:** `--fs-shadow-modal: 0 24px 60px rgba(0, 0, 0, 0.65)`, `--fs-shadow-card: 0 12px 32px rgba(0, 0, 0, 0.35)`

---

## 4. Workflow for Theme Updates

1. Edit `configs/theme.json`.
2. Regenerate frontend CSS & SVG assets:
   ```bash
   npm run theme:sync
   ```
3. Verify sync & frontend formatting:
   ```bash
   .venv/bin/python scripts/sync_theme.py --check
   cd web && npm run format:check
   ```
4. View the live interactive workbook on the running API server at `http://localhost:8001/docs/theme`.
