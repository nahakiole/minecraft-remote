"""Make the printable cheat sheet PDF from docs/print-cheat-sheet.md.

The four pages are taken out of the docs page and printed on their own with
Google Chrome, so the docs theme cannot shrink them.

    uv run python scripts/make_cheat_sheet_pdf.py
"""

from __future__ import annotations

import re
import subprocess
import sys
import tempfile
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PAGE = ROOT / "docs" / "print-cheat-sheet.md"
STYLE = ROOT / "docs" / "assets" / "css" / "print-cheat-sheet.css"
OUTPUT = ROOT / "docs" / "assets" / "minecraft-remote-cheat-sheet.pdf"
CHROME_PLACES = (
    "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
    "/usr/bin/google-chrome",
    "/usr/bin/chromium",
    r"C:\Program Files\Google\Chrome\Application\chrome.exe",
)
EXTRA_STYLE = """
body { margin: 0; font-family: "Helvetica Neue", Helvetica, Arial, sans-serif; color: #000; }
pre, code, kbd { font-family: Menlo, Consolas, "DejaVu Sans Mono", monospace; }
code { background: #f3f3f3; padding: 0 0.15em; border-radius: 2px; }
kbd { border: 1px solid #888; border-radius: 2px; padding: 0 0.25em; }
h2, h3, p, pre { margin: 0; }
"""


def standalone_html() -> str:
    sections = re.findall(r"<section class=\"pcs-page\">.*?</section>", PAGE.read_text(encoding="utf-8"), re.S)
    if len(sections) != 4:
        raise SystemExit(f"Expected 4 pages in {PAGE.name}, found {len(sections)}")
    return (
        "<!doctype html><html lang='en'><head><meta charset='utf-8'><title>Minecraft Remote cheat sheet</title>"
        f"<style>{EXTRA_STYLE}{STYLE.read_text(encoding='utf-8')}</style></head>"
        f"<body><div class='md-typeset'>{''.join(sections)}</div></body></html>"
    )


def main() -> None:
    chrome = next((place for place in CHROME_PLACES if Path(place).exists()), None)
    if chrome is None:
        raise SystemExit("Google Chrome is needed to make the PDF, and I could not find it.")
    with tempfile.TemporaryDirectory() as folder:
        html = Path(folder) / "cheat-sheet.html"
        html.write_text(standalone_html(), encoding="utf-8")
        OUTPUT.unlink(missing_ok=True)
        process = subprocess.Popen(
            [chrome, "--headless=new", "--disable-gpu", "--no-pdf-header-footer",
             f"--user-data-dir={folder}/profile", f"--print-to-pdf={OUTPUT}", html.as_uri()],
            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
        )
        deadline = time.monotonic() + 60
        while time.monotonic() < deadline and not (OUTPUT.exists() and OUTPUT.stat().st_size):
            time.sleep(0.5)
        time.sleep(1)
        process.terminate()   # Chrome sometimes stays open after printing
        process.wait(timeout=10)
    if not OUTPUT.exists():
        raise SystemExit("Chrome did not make the PDF.")
    print(f"Wrote {OUTPUT.relative_to(ROOT)}")


if __name__ == "__main__":
    sys.exit(main())
