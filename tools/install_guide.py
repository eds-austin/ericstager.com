"""Copy Trailhead's built user manual into the site and add a link back to the Trailhead page.

    python3 tools/install_guide.py ~/Projects/trailhead/build/trailhead-manual.html

The manual is built in the Trailhead repo (uv run python tools/build_manual.py), where it also ships inside the
app, so the link is added here rather than there. Running this again on an already-linked page changes nothing.
"""

import sys
from pathlib import Path

SITE = Path(__file__).resolve().parents[1]
OUT = SITE / "trailhead" / "guide" / "index.html"
MARK = 'class="site-back"'
STYLE = """<style>
.site-back { display: inline-flex; align-items: center; gap: 6px; margin-bottom: 20px; color: #8B97A6;
  font-size: 13px; text-decoration: none; }
.site-back:hover { color: #E6EDF3; text-decoration: none; }
.site-back svg { width: 16px; height: 16px; fill: none; stroke: currentColor; stroke-width: 1.75;
  stroke-linecap: round; stroke-linejoin: round; }
@media print { .site-back { display: none; } }
</style>
"""
LINK = ('<a class="site-back" href="../"><svg viewBox="0 0 24 24" aria-hidden="true"><path d="m12 19-7-7 7-7"/>'
        '<path d="M19 12H5"/></svg>Trailhead website</a>\n  ')


def main() -> None:
    src = Path(sys.argv[1]) if len(sys.argv) > 1 else OUT
    html = src.read_text(encoding="utf-8")
    if MARK not in html:
        anchor = '<div class="brand">'
        if html.count(anchor) != 1 or html.count("</head>") != 1:
            sys.exit("install_guide: the manual's layout changed; update tools/install_guide.py")
        html = html.replace("</head>", STYLE + "</head>").replace(anchor, LINK + anchor)
    OUT.write_text(html, encoding="utf-8")
    print(f"wrote {OUT.relative_to(SITE)}")


if __name__ == "__main__":
    main()
