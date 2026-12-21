#!/usr/bin/env python3
"""Render a branded still (thumbnail / end-card / title-slam) from templates/.

Templates are 1920x1080 HTML using the library Bungee + Geist Mono fonts
(copied from the v2-video project). This script swaps the {{TOKENS}},
screenshots it in headless Chrome, and downscales to a 1280px JPEG.

Examples:
  python3 make-template.py thumbnail --line1 PRESS --line2-white THE \
      --line2-green BUTTON --hero-img frame.jpg --out thumb.jpg
  python3 make-template.py end-card --brand OUTREACH --cta "START FREE" \
      --score 015000 --out end.jpg
"""
import argparse
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent
CHROME = "/usr/bin/google-chrome"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("template", choices=["thumbnail", "end-card", "title-slam"])
    ap.add_argument("--label", default="OUTREACH // BUTTON LAUNCH")
    ap.add_argument("--line1", default="PRESS")
    ap.add_argument("--line2-white", default="THE")
    ap.add_argument("--line2-green", default="BUTTON")
    ap.add_argument("--sub", default="Cold outreach, ranked before sending.")
    ap.add_argument("--foot", default="VERIFIED COMPANIES · CONTACTS · EVIDENCE")
    ap.add_argument("--brand", default="OUTREACH")
    ap.add_argument("--cta", default="START FREE")
    ap.add_argument("--score", default="015000")
    ap.add_argument("--kicker", default="INTRODUCING")
    ap.add_argument("--hero-img", default="")
    ap.add_argument("--out", required=True)
    a = ap.parse_args()

    html = (ROOT / "templates" / f"{a.template}.html").read_text()
    hero = Path(a.hero_img).resolve().as_uri() if a.hero_img else ""
    repl = {
        "{{LABEL}}": a.label,
        "{{LINE1}}": a.line1,
        "{{LINE2_WHITE}}": a.line2_white,
        "{{LINE2_GREEN}}": a.line2_green,
        "{{SUB}}": a.sub,
        "{{FOOT}}": a.foot,
        "{{BRAND}}": a.brand,
        "{{CTA}}": a.cta,
        "{{SCORE}}": a.score,
        "{{KICKER}}": a.kicker,
        "{{HERO_IMG}}": hero,
    }
    for k, v in repl.items():
        html = html.replace(k, v)

    with tempfile.TemporaryDirectory() as td:
        page = Path(td) / "render.html"
        page.write_text(html)
        png = Path(td) / "shot.png"
        r = subprocess.run(
            [CHROME, "--headless", "--disable-gpu", "--no-sandbox", "--hide-scrollbars",
             "--window-size=1920,1080", "--virtual-time-budget=4000",
             f"--screenshot={png}", page.resolve().as_uri()],
            capture_output=True, text=True)
        if r.returncode != 0 or not png.exists():
            print(r.stderr[-500:], file=sys.stderr)
            sys.exit("chrome screenshot failed")
        out = Path(a.out)
        out.parent.mkdir(parents=True, exist_ok=True)
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(png),
                        "-vf", "scale=1280:720", "-q:v", "4", str(out)], check=True)
    print("wrote", a.out)


if __name__ == "__main__":
    main()
