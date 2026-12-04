"""Copy an app's built user manual into the site and add a link back to the app's page.

    python3 tools/install_guide.py trailhead ~/Projects/trailhead/build/trailhead-manual.html
    python3 tools/install_guide.py discproof ~/Projects/discproof/build/discproof-manual.html

Each manual is built in its app's repo (tools/build_manual.py), where it also ships inside the app, so the link is
added here rather than there. It goes to <app>/guide/index.html. Running this again on an already-linked page
changes nothing.
"""

import sys
from pathlib import Path

SITE = Path(__file__).resolve().parents[1]
APPS = {"trailhead": "Trailhead", "discproof": "DiscProof", "pipit": "Pipit"}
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
        '<path d="M19 12H5"/></svg>{name} website</a>\n  ')


def main() -> None:
    if len(sys.argv) not in (2, 3) or sys.argv[1] not in APPS:
        sys.exit(f"usage: install_guide.py {{{'|'.join(APPS)}}} [built-manual.html]")
    app = sys.argv[1]
    out = SITE / app / "guide" / "index.html"
    src = Path(sys.argv[2]) if len(sys.argv) == 3 else out
    html = src.read_text(encoding="utf-8")
    if MARK not in html:
        anchor = '<div class="brand">'
        if html.count(anchor) != 1 or html.count("</head>") != 1:
            sys.exit("install_guide: the manual's layout changed; update tools/install_guide.py")
        link = LINK.format(name=APPS[app])
        html = html.replace("</head>", STYLE + "</head>").replace(anchor, link + anchor)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(html, encoding="utf-8")
    print(f"wrote {out.relative_to(SITE)}")


if __name__ == "__main__":
    main()
