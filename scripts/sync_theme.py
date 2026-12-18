"""Synchronize `configs/theme.json` tokens into frontend CSS variables and SVG favicon assets."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
SRC_DIR = REPO_ROOT / "src"
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from finsight.api.theme import (  # noqa: E402
    load_theme_tokens,
    render_css_variables,
    render_favicon_svg,
    render_readme_hero_svg,
    render_readme_palette_svg,
)

TOKENS_CSS_PATH = REPO_ROOT / "web" / "src" / "theme" / "tokens.css"
FAVICON_SVG_PATH = REPO_ROOT / "web" / "public" / "favicon.svg"
README_HERO_SVG_PATH = REPO_ROOT / "docs" / "assets" / "readme-hero.svg"
README_PALETTE_SVG_PATH = REPO_ROOT / "docs" / "assets" / "theme-strip.svg"


def sync_theme(*, check: bool = False) -> int:
    """Write or verify frontend & docs theme assets derived from `configs/theme.json`."""
    tokens = load_theme_tokens()
    expected_css = render_css_variables(tokens) + "\n"
    expected_svg = render_favicon_svg(tokens) + "\n"
    expected_hero = render_readme_hero_svg(tokens) + "\n"
    expected_palette = render_readme_palette_svg(tokens) + "\n"

    targets = [
        (TOKENS_CSS_PATH, expected_css),
        (FAVICON_SVG_PATH, expected_svg),
        (README_HERO_SVG_PATH, expected_hero),
        (README_PALETTE_SVG_PATH, expected_palette),
    ]

    if check:
        drifted = [
            path
            for path, expected in targets
            if not path.is_file() or path.read_text(encoding="utf-8") != expected
        ]
        if drifted:
            for path in drifted:
                print(f"Theme drift detected: {path}", file=sys.stderr)
            print("Run `npm run theme:sync` to regenerate frontend theme assets.", file=sys.stderr)
            return 1
        print("Theme assets match configs/theme.json.")
        return 0

    for path, content in targets:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content, encoding="utf-8")
        print(f"Wrote {path.relative_to(REPO_ROOT)}")
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Generate frontend theme CSS/SVG assets from configs/theme.json."
    )
    parser.add_argument(
        "--check",
        action="store_true",
        help="Verify generated files are up to date without modifying them.",
    )
    args = parser.parse_args(argv)
    return sync_theme(check=args.check)


if __name__ == "__main__":
    raise SystemExit(main())
