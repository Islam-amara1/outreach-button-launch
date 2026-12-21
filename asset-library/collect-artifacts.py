#!/usr/bin/env python3
"""Artifact collector: shortlist B-roll / slideshow assets from free sources
and keep a license ledger. Downloads nothing by itself (except API metadata):
you pick from the shortlist, then download the picks and append ledger rows.

Sources (ranked for client work):
  pexels   photos+video, free commercial use, no attribution required.
           Needs PEXELS_API_KEY (free) in env.
  pixabay  photos+video, Pixabay Content License (commercial, no standalone
           resale). Needs PIXABAY_API_KEY (free) in env.
  archive  Internet Archive / Prelinger (keyless). Only use items whose page
           carries a Public Domain/CC0 dedication — check licenseurl.

Usage:
  python3 collect-artifacts.py --source archive --query "factory conveyor" --type video
  python3 collect-artifacts.py --source pexels --query "warehouse robot" --type video
  python3 collect-artifacts.py --source pixabay --query "office team" --type photo
  python3 collect-artifacts.py --ledger-append shortlists/pexels-warehouse-robot.json --ids 123,456

Writes shortlists/<source>-<slug>.json with normalized candidates.
"""
import argparse
import datetime
import json
import os
import urllib.parse
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent
UA = {"User-Agent": "asset-library-collector/1.0 (personal use)"}


def get_json(url, headers=None):
    req = urllib.request.Request(url, headers={**UA, **(headers or {})})
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.loads(r.read().decode())


def slug(s):
    return "".join(c if c.isalnum() else "-" for c in s.lower()).strip("-")[:40]


def search_pexels(q, mtype, limit):
    key = os.environ.get("PEXELS_API_KEY")
    if not key:
        raise SystemExit("PEXELS_API_KEY not set. Get a free key at https://www.pexels.com/api/ "
                         "then: export PEXELS_API_KEY=...")
    h = {"Authorization": key}
    base = "https://api.pexels.com/videos/search" if mtype == "video" else "https://api.pexels.com/v1/search"
    url = f"{base}?{urllib.parse.urlencode({'query': q, 'per_page': limit, 'orientation': 'landscape'})}"
    d = get_json(url, h)
    out = []
    if mtype == "video":
        for v in d.get("videos", []):
            files = [f for f in v.get("video_files", []) if f.get("file_type") == "video/mp4"]
            best = max(files, key=lambda f: f.get("width", 0), default=None)
            out.append({
                "source": "pexels", "id": v["id"], "title": (v.get("url") or "").split("/")[-2].replace("-", " "),
                "page_url": v.get("url"), "creator": (v.get("user") or {}).get("name"),
                "width": v.get("width"), "height": v.get("height"), "duration_s": v.get("duration"),
                "preview_url": (v.get("image") or ""), "file_url": (best or {}).get("link"),
                "license": "Pexels License (free commercial use, no attribution required; "
                           "no standalone resale; check releases for people/brands)",
                "attribution_required": False,
            })
    else:
        for p in d.get("photos", []):
            out.append({
                "source": "pexels", "id": p["id"], "title": " ".join(p.get("alt", "").split()[:8]),
                "page_url": p.get("url"), "creator": (p.get("photographer") or ""),
                "width": p.get("width"), "height": p.get("height"), "duration_s": None,
                "preview_url": (p.get("src") or {}).get("medium"), "file_url": (p.get("src") or {}).get("original"),
                "license": "Pexels License (free commercial use, no attribution required; "
                           "no standalone resale; check releases for people/brands)",
                "attribution_required": False,
            })
    return out


def search_pixabay(q, mtype, limit):
    key = os.environ.get("PIXABAY_API_KEY")
    if not key:
        raise SystemExit("PIXABAY_API_KEY not set. Get a free key at https://pixabay.com/api/docs/ "
                         "then: export PIXABAY_API_KEY=...")
    if mtype == "video":
        url = "https://pixabay.com/api/videos/?" + urllib.parse.urlencode(
            {"key": key, "q": q, "per_page": limit, "video_type": "all"})
        d = get_json(url)
        out = []
        for v in d.get("hits", []):
            f = (v.get("videos") or {}).get("large") or {}
            out.append({
                "source": "pixabay", "id": v["id"], "title": " ".join(v.get("tags", "").split(", ")[:4]),
                "page_url": v.get("pageURL"), "creator": v.get("user"),
                "width": f.get("width"), "height": f.get("height"), "duration_s": v.get("duration"),
                "preview_url": v.get("picture_id") and f"https://i.vimeocdn.com/video/{v.get('picture_id')}_295x166.jpg",
                "file_url": f.get("url"),
                "license": "Pixabay Content License (commercial use OK if embedded in larger work; "
                           "no standalone resale; judge by upload date on page)",
                "attribution_required": False,
            })
        return out
    url = "https://pixabay.com/api/?" + urllib.parse.urlencode(
        {"key": key, "q": q, "per_page": limit, "image_type": "photo", "orientation": "horizontal"})
    d = get_json(url)
    return [{
        "source": "pixabay", "id": p["id"], "title": " ".join(p.get("tags", "").split(", ")[:4]),
        "page_url": p.get("pageURL"), "creator": p.get("user"),
        "width": p.get("imageWidth"), "height": p.get("imageHeight"), "duration_s": None,
        "preview_url": p.get("webformatURL"), "file_url": p.get("largeImageURL"),
        "license": "Pixabay Content License (commercial use OK if embedded in larger work; "
                   "no standalone resale; judge by upload date on page)",
        "attribution_required": False,
    } for p in d.get("hits", [])]


def search_archive(q, mtype, limit):
    # Prelinger-centric keyless search; licenseurl must be checked per item.
    query = f"collection:prelinger AND ({q})" + (" AND mediatype:movies" if mtype == "video" else "")
    params = [("q", query), ("fl[]", "identifier"), ("fl[]", "title"), ("fl[]", "licenseurl"),
              ("fl[]", "creator"), ("fl[]", "downloads"), ("rows", str(limit)), ("output", "json")]
    d = get_json("https://archive.org/advancedsearch.php?" + urllib.parse.urlencode(params))
    out = []
    for doc in (d.get("response") or {}).get("docs", []):
        ident = doc.get("identifier", "")
        out.append({
            "source": "archive.org", "id": ident, "title": doc.get("title", ""),
            "page_url": f"https://archive.org/details/{ident}", "creator": doc.get("creator"),
            "width": None, "height": None, "duration_s": None,
            "preview_url": f"https://archive.org/services/img/{ident}",
            "file_url": f"https://archive.org/download/{ident}/",
            "license": doc.get("licenseurl") or "UNSPECIFIED — verify on item page "
                        "(only use items with Public Domain/CC0 dedication)",
            "attribution_required": False, "downloads": doc.get("downloads"),
        })
    return out


SEARCHERS = {"pexels": search_pexels, "pixabay": search_pixabay, "archive": search_archive}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--source", choices=list(SEARCHERS), default="archive")
    ap.add_argument("--query")
    ap.add_argument("--type", choices=["video", "photo"], default="video")
    ap.add_argument("--limit", type=int, default=12)
    ap.add_argument("--ledger-append", metavar="SHORTLIST.json")
    ap.add_argument("--ids", help="comma-separated candidate ids to ledger (default: all)")
    ap.add_argument("--note", default="")
    a = ap.parse_args()

    if a.ledger_append:
        data = json.load(open(a.ledger_append))
        ids = [x.strip() for x in a.ids.split(",")] if a.ids else None
        ledger = ROOT / "licenses" / "ledger.jsonl"
        ledger.parent.mkdir(parents=True, exist_ok=True)
        n = 0
        with ledger.open("a") as f:
            for c in data["candidates"]:
                if ids is not None and str(c["id"]) not in ids:
                    continue
                row = {
                    "retrieved_at": datetime.date.today().isoformat(),
                    "source": c["source"], "candidate_id": c["id"], "title": c["title"],
                    "page_url": c["page_url"], "creator": c.get("creator"),
                    "license": c["license"], "attribution_required": c["attribution_required"],
                    "file_url": c.get("file_url"), "file_local": "",
                    "terms_snapshot": "save a dated copy/screenshot of the license page at download time",
                    "note": a.note,
                }
                f.write(json.dumps(row) + "\n")
                n += 1
        print(f"appended {n} rows to {ledger}")
        return

    if not a.query:
        ap.error("--query is required (or use --ledger-append)")

    cands = SEARCHERS[a.source](a.query, a.type, a.limit)
    payload = {
        "source": a.source, "query": a.query, "type": a.type,
        "retrieved_at": datetime.date.today().isoformat(),
        "candidates": cands,
    }
    outdir = ROOT / "shortlists"
    outdir.mkdir(parents=True, exist_ok=True)
    out = outdir / f"{a.source}-{slug(a.query)}.json"
    out.write_text(json.dumps(payload, indent=2) + "\n")
    print(f"{len(cands)} candidates -> {out}")
    for c in cands:
        res = f"{c.get('width')}x{c.get('height')}" if c.get("width") else "?x?"
        dur = f"{c['duration_s']}s " if c.get("duration_s") else ""
        print(f"  [{c['id']}] {res} {dur}{c['title'][:60]} — {c['page_url']}")
    print("next: show picks to the user, download only picked file_urls, then:")
    print(f"  python3 collect-artifacts.py --ledger-append {out} --ids <picked ids>")


if __name__ == "__main__":
    main()
