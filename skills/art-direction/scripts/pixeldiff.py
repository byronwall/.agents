# /// script
# dependencies = ["pillow"]
# ///
"""Compare two folders of same-size screenshots: `pixeldiff.py BEFORE_DIR AFTER_DIR [--pair a=b]`.

Files match by name. A trial style must leave the default view pixel-identical, so every
file prints `identical` or `DIFF` with the bounding box and the count of changed pixels.
Exit 1 when any file differs or is missing. Use `--strip-prefix` to match `today-x.png`
against `default-x.png`: `--strip-prefix today- default-`.
"""
import argparse, os, sys
from PIL import Image, ImageChops

ap = argparse.ArgumentParser()
ap.add_argument("before"); ap.add_argument("after")
ap.add_argument("--strip-prefix", nargs=2, metavar=("BEFORE_PREFIX", "AFTER_PREFIX"), default=("", ""))
a = ap.parse_args()
bad = 0
for f in sorted(os.listdir(a.before)):
    if not f.endswith(".png"):
        continue
    g = a.after + "/" + a.strip_prefix[1] + f[len(a.strip_prefix[0]):] if f.startswith(a.strip_prefix[0]) else a.after + "/" + f
    if not os.path.exists(g):
        print(f, "MISSING", g); bad += 1; continue
    x, y = Image.open(a.before + "/" + f).convert("RGB"), Image.open(g).convert("RGB")
    if x.size != y.size:
        print(f, "SIZE", x.size, y.size); bad += 1; continue
    d = ImageChops.difference(x, y)
    bb = d.getbbox()
    if bb is None:
        print(f, "identical")
    else:
        n = sum(1 for p in d.get_flattened_data() if p != (0, 0, 0)) if hasattr(d, "get_flattened_data") else sum(1 for p in d.getdata() if p != (0, 0, 0))
        print(f, "DIFF bbox", bb, "px", n); bad += 1
sys.exit(1 if bad else 0)
