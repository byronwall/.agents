# /// script
# requires-python = ">=3.10"
# dependencies = ["pillow"]
# ///
"""Fetch reference artworks from open-access museum collections into a mood board.

Usage:
  uv run fetch_art.py "Piet Mondrian" "Sophie Taeuber-Arp" --out <art>/refs [--per 4]
  uv run fetch_art.py "Piet Mondrian: Broadway Boogie Woogie" --out <art>/refs
  uv run fetch_art.py "Du Bois: Atlanta University chart" --loose --sources commons --out <art>/refs
  uv run fetch_art.py --out <art>/refs --drop piet-mondrian/aic-144467.jpg

--loose skips the artist check, for works credited to a team or a studio (the Du Bois
charts are credited to "Atlanta University students"). Cut the misses with --drop.

Each query is an artist name, optionally followed by ": <title words>".
Sources, in order: Art Institute of Chicago, The Met, Wikimedia Commons.

Public-domain works download at up to 1200px. A work that is not public domain
downloads only as a 400px thumbnail, marked "restricted" in manifest.json. A
restricted image is for a local look only: never pass it to an image generator,
never commit it, never publish it.

Writes <out>/<artist-slug>/<source>-<id>.jpg, <out>/manifest.json, <out>/sheet.png.
"""
import argparse
import io
import json
import re
import sys
import time
import unicodedata
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

from PIL import Image, ImageDraw

UA = "art-direction-skill/1.0 (personal design research)"
FULL, THUMB = 1200, 400


def get(url, raw=False):
    req = urllib.request.Request(url, headers={"User-Agent": UA, "AIC-User-Agent": UA})
    for wait in (0, 5, 15, 40):  # Wikimedia answers 429 when asked too fast
        time.sleep(wait)
        try:
            with urllib.request.urlopen(req, timeout=30) as r:
                data = r.read()
            return data if raw else json.loads(data)
        except urllib.error.HTTPError as e:
            if e.code != 429:
                raise
    raise RuntimeError("HTTP 429 four times: wait a minute and run again")


def slug(s):
    return re.sub(r"[^a-z0-9]+", "-", s.lower()).strip("-")


def fold(s):
    s = unicodedata.normalize("NFKD", s or "").encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z0-9]+", " ", s)


LOOSE = False  # --loose: trust the search, skip the artist check (works credited to a studio or team)


def artist_match(artist, name):
    # The last name must appear in the record's artist field, and at least half of the other
    # names (3+ letters). "Marlow Moss" does not match a "Moss" who made a sampler in 1824, and
    # "Charles Joseph Minard" matches Commons' "Charles Minard".
    if LOOSE:
        return True
    have = set(fold(name).split())
    words = [w for w in fold(artist).split() if len(w) > 2]
    if not words or words[-1] not in have:
        return False
    others = words[:-1]
    return sum(w in have for w in others) * 2 >= len(others)


def from_aic(artist, words, n):
    q = urllib.parse.quote(f"{artist} {words}".strip())
    fields = "id,title,artist_title,date_display,image_id,is_public_domain"
    url = f"https://api.artic.edu/api/v1/artworks/search?q={q}&limit={n * 4}&fields={fields}"
    out = []
    for a in get(url).get("data", []):
        if not a.get("image_id") or not artist_match(artist, a.get("artist_title")):
            continue
        out.append({
            "source": "aic", "id": str(a["id"]), "title": a["title"],
            "artist": a["artist_title"], "date": a.get("date_display"),
            "public_domain": bool(a.get("is_public_domain")),
            "image": f"https://www.artic.edu/iiif/2/{a['image_id']}/full/843,/0/default.jpg",
            "page": f"https://www.artic.edu/artworks/{a['id']}",
        })
    return out


def from_met(artist, words, n):
    q = urllib.parse.quote(f"{artist} {words}".strip())
    url = f"https://collectionapi.metmuseum.org/public/collection/v1.1/search?hasImages=true&q={q}&limit={n * 5}"
    out = []
    for oid in (get(url).get("objectIDs") or [])[: n * 5]:
        try:
            o = get(f"https://collectionapi.metmuseum.org/public/collection/v1/objects/{oid}")
        except Exception:
            continue
        img = o.get("primaryImage") or o.get("primaryImageSmall")
        if not img or not artist_match(artist, o.get("artistDisplayName")):
            continue
        out.append({
            "source": "met", "id": str(oid), "title": o.get("title"),
            "artist": o.get("artistDisplayName"), "date": o.get("objectDate"),
            "public_domain": bool(o.get("isPublicDomain")),
            "image": img, "page": o.get("objectURL"),
        })
    return out


def from_commons(artist, words, n):
    q = urllib.parse.quote(f"{artist} {words} filetype:bitmap".strip())
    url = (
        "https://commons.wikimedia.org/w/api.php?action=query&format=json&generator=search"
        f"&gsrsearch={q}&gsrnamespace=6&gsrlimit={n * 4}&prop=imageinfo"
        f"&iiprop=url%7Cextmetadata&iiurlwidth={FULL}"
    )
    pages = (get(url).get("query") or {}).get("pages", {})
    out = []
    for p in sorted(pages.values(), key=lambda p: p.get("index", 0)):
        info = (p.get("imageinfo") or [{}])[0]
        meta = info.get("extmetadata", {})
        lic = (meta.get("LicenseShortName") or {}).get("value", "")
        who = re.sub("<[^>]+>", "", (meta.get("Artist") or {}).get("value", ""))
        if not artist_match(artist, who):
            continue
        pd = bool(re.search(r"public domain|^pd|cc0", lic, re.I))
        out.append({
            "source": "commons", "id": str(p["pageid"]),
            "title": re.sub(r"^File:|\.\w+$", "", p["title"]),
            "artist": who.strip()[:80] or artist,
            "date": re.sub("<[^>]+>.*", "", (meta.get("DateTimeOriginal") or {}).get("value") or "").strip()[:20] or None,
            "public_domain": pd, "license": lic,
            "image": info.get("thumburl") or info.get("url"), "page": info.get("descriptionurl"),
        })
    return out


def save(rec, folder):
    data = get(rec["image"], raw=True)
    im = Image.open(io.BytesIO(data)).convert("RGB")
    cap = FULL if rec["public_domain"] else THUMB
    im.thumbnail((cap, cap))
    path = folder / f"{rec['source']}-{rec['id']}.jpg"
    im.save(path, quality=90)
    return path


def sheet(items, out, cols=4, cell=300):
    rows = (len(items) + cols - 1) // cols
    W, H = cols * (cell + 12) + 12, rows * (cell + 52) + 12
    canvas = Image.new("RGB", (W, H), "#f4f2ec")
    d = ImageDraw.Draw(canvas)
    for i, (path, rec) in enumerate(items):
        x, y = 12 + (i % cols) * (cell + 12), 12 + (i // cols) * (cell + 52)
        im = Image.open(path)
        im.thumbnail((cell, cell))
        canvas.paste(im, (x + (cell - im.width) // 2, y + (cell - im.height) // 2))
        tag = "" if rec["public_domain"] else "  [restricted]"
        d.text((x, y + cell + 6), f"{rec['artist'][:34]}{tag}", fill="#222")
        d.text((x, y + cell + 22), f"{(rec['title'] or '')[:40]} ({rec.get('date') or '?'})", fill="#555")
    canvas.save(out)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("queries", nargs="*", help='"Artist" or "Artist: title words"')
    ap.add_argument("--loose", action="store_true", help="skip the artist check; curate by eye")
    ap.add_argument("--drop", nargs="+", default=[], help="files (as in manifest.json) to remove; the sheet is rebuilt")
    ap.add_argument("--out", required=True)
    ap.add_argument("--per", type=int, default=4, help="works to keep per query")
    ap.add_argument("--sources", default="aic,met,commons")
    a = ap.parse_args()
    global LOOSE
    LOOSE = a.loose

    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    man_path = out / "manifest.json"
    manifest = json.loads(man_path.read_text()) if man_path.exists() else []
    seen = {(m["source"], m["id"]) for m in manifest}
    fetchers = {"aic": from_aic, "met": from_met, "commons": from_commons}

    for f in a.drop:
        manifest = [m for m in manifest if m["file"] != f]
        (out / f).unlink(missing_ok=True)
        print(f"dropped {f}")

    for query in a.queries:
        artist, _, words = (s.strip() for s in query.partition(":"))
        folder = out / slug(artist)
        folder.mkdir(exist_ok=True)
        got = 0
        for src in a.sources.split(","):
            if got >= a.per:
                break
            try:
                recs = fetchers[src](artist, words, a.per)
            except Exception as e:
                print(f"  {src}: {e}", file=sys.stderr)
                continue
            # Public-domain works first: they are the ones we can use fully.
            for rec in sorted(recs, key=lambda r: not r["public_domain"]):
                if got >= a.per or (rec["source"], rec["id"]) in seen:
                    continue
                try:
                    path = save(rec, folder)
                except Exception as e:
                    print(f"  skip {rec['source']}-{rec['id']}: {e}", file=sys.stderr)
                    continue
                rec["file"] = str(path.relative_to(out))
                rec["use"] = "full" if rec["public_domain"] else "restricted"
                manifest.append(rec)
                seen.add((rec["source"], rec["id"]))
                got += 1
                print(f"{rec['use']:10} {rec['file']}  {rec['title']} ({rec.get('date')})")
        if got == 0:
            print(f"none found for {query!r}: try a title, another spelling, or a movement name", file=sys.stderr)

    man_path.write_text(json.dumps(manifest, indent=2))
    sheet([(out / m["file"], m) for m in manifest], out / "sheet.png")
    print(f"\n{len(manifest)} works. Manifest: {man_path}  Sheet: {out / 'sheet.png'}")


if __name__ == "__main__":
    main()
