"""House-style portal pages: generated figures stay current, kit assets are served safely, and pages keep the rules."""

from __future__ import annotations

import re
import subprocess
import sys
from pathlib import Path

from comatrix_portal.server import TwoRoomPortalApp

ROOT = Path(__file__).resolve().parents[1]
STATIC = ROOT / "packages" / "comatrix_portal" / "static"
LABELS = {"Measured", "Simulated", "Planning estimate", "Assumed", "Not known", "Illustrative"}


def test_generated_figures_are_current() -> None:
    res = subprocess.run([sys.executable, str(ROOT / "scripts" / "build_portal_figures.py"), "--check"],
                         capture_output=True, text=True)
    assert res.returncode == 0, res.stdout + res.stderr


def test_house_kit_assets_served_and_contained() -> None:
    app = TwoRoomPortalApp()
    try:
        st, hdrs, body = app.handle_request("GET", "/static/house-kit/tokens.css")
        assert st == 200 and hdrs["Content-Type"].startswith("text/css") and b"--rust" in body
        for font in ("/static/house-kit/fonts/source-serif-4-latin-wght-normal.woff2",
                     "/static/fonts/inter-latin-wght-normal.woff2", "/static/fonts/jetbrains-mono-latin-wght-normal.woff2"):
            st, hdrs, _ = app.handle_request("GET", font)
            assert st == 200 and hdrs["Content-Type"] == "font/woff2", font
        st, _, _ = app.handle_request("GET", "/static/fonts/../editorial.css")
        assert st == 404
        for bad in ("/static/house-kit/drawkit/scene.py", "/static/house-kit/../editorial.css",
                    "/static/house-kit/../../server.py", "/static/house-kit/", "/static/house-kit/README.md"):
            st, _, _ = app.handle_request("GET", bad)
            assert st == 404, bad
    finally:
        app.close()


def test_key_pages_follow_house_rules() -> None:
    for name in ("index.html", "landing.html", "whitepaper.html"):
        html = (STATIC / name).read_text(encoding="utf-8")
        assert len(re.findall(r"<h1\b", html)) == 1, f"{name}: one <h1> per page"
        assert "svg class=\"dk\"" in html, f"{name}: a drawn figure"
        labels = re.findall(r"data-hk-label>([^<]*)<", html)
        assert labels and set(labels) <= LABELS, f"{name}: labels {labels}"
        # "Illustrative" is for drawings only: every figure of numbers (a chart) carries one of the five data labels
        for chart in re.findall(r'<figure class="hk-figure cm-figure">.*?</figure>', html, re.S):
            if "cm-chart" in chart:
                assert re.search(r"data-hk-label>(Measured|Simulated|Planning estimate|Assumed|Not known)<", chart), name
        assert not re.search(r"(?<![\w&])#[0-9a-fA-F]{6}\b", html), f"{name}: raw colour"
        # a not-run step is shown as words, never as a zero
        assert "<em>0</em>" not in html
