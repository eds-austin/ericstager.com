#!/usr/bin/env python3
"""Screenshot the site's pages at desktop and phone size, to check a change before it's published.

    tools/screenshots.py                 # the home page, app pages and download pages
    tools/screenshots.py home trailhead  # only these

Saves preview/<page>-desktop.png and preview/<page>-phone.png (ignored by git). Needs Chromium.
"""

import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

SITE = Path(__file__).resolve().parents[1]
PREVIEW = SITE / "preview"
PAGES = {"home": "index.html", "trailhead": "trailhead/index.html", "discproof": "discproof/index.html",
         "pipit": "pipit/index.html",
         "trailhead-download": "trailhead/download/index.html",
         "discproof-download": "discproof/download/index.html"}
SIZES = {"desktop": (1440, 4500), "phone": (390, 9000)}  # tall enough for the whole page
BROWSERS = ("chromium-browser", "chromium", "google-chrome")


def main() -> None:
    names = sys.argv[1:] or list(PAGES)
    if not set(names) <= set(PAGES):
        sys.exit(f"usage: screenshots.py [{'|'.join(PAGES)}]...")
    browser = next((found for name in BROWSERS if (found := shutil.which(name))), None)
    if browser is None:
        sys.exit("screenshots: Chromium not found")
    PREVIEW.mkdir(exist_ok=True)
    for name in names:
        for size, (width, height) in SIZES.items():
            image = PREVIEW / f"{name}-{size}.png"
            image.unlink(missing_ok=True)  # so an old image can't pass for a new one
            with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as profile:
                result = subprocess.run(
                    [browser, "--headless=new", f"--user-data-dir={profile}", "--hide-scrollbars",
                     f"--window-size={width},{height}", f"--screenshot={image}", (SITE / PAGES[name]).as_uri()],
                    capture_output=True, text=True, timeout=60)
            if result.returncode or not image.exists():
                sys.exit(f"screenshots: no image for {name} at {size} size\n{result.stderr[-2000:]}")
            print(image.relative_to(SITE))


if __name__ == "__main__":
    main()
