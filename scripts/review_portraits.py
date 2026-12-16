"""Check every installed expression portrait and save which ones look alike (needs numpy and Pillow).

    python scripts/review_portraits.py            # checks and writes presets/portraits/review.json
    python scripts/review_portraits.py --check    # only checks

Fails when a picture is damaged, is not an opaque 40x40 tile, or a form has no portrait for an expression. Two expressions are
alike when, leaving out the background template, at most THRESHOLD pixels of the figure differ. ``drawn`` is a bit mask, in the
order of the manifest's emotions, of the faces that come from this app's atlases instead of the published collection.
"""
from __future__ import annotations

import argparse
import hashlib
import io
import json
import sys
from itertools import combinations
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
THRESHOLD = 3
VISIBLE = 40  # template pixels a tile needs to show before its figure can be told from its background


def review(library: Path, art: Path) -> tuple[dict, list[str]]:
    raw = (library / "manifest.json").read_bytes()
    manifest = json.loads(raw)
    packs = [(library / name).read_bytes() for name in manifest["packs"]]
    emotions, problems, pixels = manifest["emotions"], [], {}
    for name, meta in manifest["files"].items():
        data = packs[meta["pmd"]][meta["offset"]:meta["offset"] + meta["size"]]
        if hashlib.sha256(data).hexdigest() != meta["sha256"]:
            problems.append(f"damaged: {name}")
            continue
        tile = np.asarray(Image.open(io.BytesIO(data)).convert("RGBA"))
        if tile.shape != (40, 40, 4) or tile[..., 3].min() < 255:
            problems.append(f"not an opaque 40x40 tile: {name}")
        pixels[name] = tile[..., :3]
    templates = {e: np.asarray(Image.open(art / "backgrounds" / m["file"]).convert("RGB"))
                 for e, m in manifest["backgrounds"]["templates"].items()}
    atlases, alike, drawn = {}, {}, {}
    for key, entry in manifest["entries"].items():
        problems += [f"missing: {key} {e}" for e in emotions if e not in entry]
        have = [e for e in emotions if entry.get(e) in pixels]
        sky = {e: (pixels[entry[e]] == templates[e]).all(-1) for e in have}
        pairs = []
        for a, b in combinations([e for e in have if sky[e].sum() >= VISIBLE], 2):
            n = int(((pixels[entry[a]] != pixels[entry[b]]).any(-1) & ~(sky[a] & sky[b])).sum())
            if n <= THRESHOLD:
                pairs.append([a, b, n])
        if pairs:
            alike[key] = pairs
        record = manifest["sources"].get(key, {})
        if record.get("kind") != "generated":
            continue
        if record["file"] not in atlases:
            atlases[record["file"]] = np.asarray(Image.open(art / record["file"]).convert("RGBA"))
        atlas, (columns, rows) = atlases[record["file"]], record["grid"]
        if atlas.shape[:2] != (40 * rows, 40 * columns):
            continue  # scaled when it was packed: its cells cannot be matched pixel by pixel
        mask = 0
        for e, (x, y) in record["cells"].items():
            cell = atlas[y * 40:y * 40 + 40, x * 40:x * 40 + 40]
            solid = cell[..., 3] == 255
            if e in have and solid.any() and (cell[..., :3][solid] == pixels[entry[e]][solid]).all():
                mask |= 1 << emotions.index(e)
        drawn[key] = mask
    return {"version": 1, "manifest_sha256": hashlib.sha256(raw).hexdigest(), "threshold": THRESHOLD, "alike": alike, "drawn": drawn}, problems


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--library", type=Path, default=ROOT / "silvers_hoard/presets/portraits")
    parser.add_argument("--art", type=Path, default=ROOT / "art/portraits")
    parser.add_argument("--check", action="store_true", help="Only check; do not write review.json")
    args = parser.parse_args()
    result, problems = review(args.library, args.art)
    print(json.dumps({"forms_alike": len({k.split('|')[0] for k in result["alike"]}), "pairs": sum(map(len, result["alike"].values())),
                      "drawn": sum(bin(m).count("1") for m in result["drawn"].values()), "problems": len(problems)}))
    for line in problems[:40]:
        print(line)
    if not args.check:
        sys.path.insert(0, str(ROOT))
        from silvers_hoard.hoard_link.atomic import write_bytes_atomic
        write_bytes_atomic(args.library / "review.json", json.dumps(result, separators=(",", ":")).encode("utf8"))
    return 1 if problems else 0


if __name__ == "__main__":
    raise SystemExit(main())
