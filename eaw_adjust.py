#!/usr/bin/env python3
"""EAW-based advance-width adjustment for Firge fonts.

Rules (Unicode East Asian Width, TR11):
  W / F / J          -> full width (unchanged)
  H / Na / N         -> half width (Neutral treated as narrow)
  A (Ambiguous)      -> half width if --ambiguous=half, else full width

Horizontal scaling only; vertical metrics untouched.

Usage:
  python3 eaw_adjust.py <input.ttf> <output.ttf> [--ambiguous half|full]
"""
import argparse
import unicodedata
from fontTools.ttLib import TTFont


def target_width(cp, ambiguous_mode, full_width, half_width):
    ea = unicodedata.east_asian_width(chr(cp))
    if ea in ("W", "F", "J"):
        return full_width
    if ea in ("H", "Na", "N"):
        return half_width
    if ea == "A":
        return half_width if ambiguous_mode == "half" else full_width
    return None  # unknown -> leave untouched


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("input")
    ap.add_argument("output")
    ap.add_argument("--ambiguous", choices=("half", "full"), default="half")
    args = ap.parse_args()

    font = TTFont(args.input)
    glyf = font["glyf"]
    hmtx = font["hmtx"]
    cmap = font.getBestCmap()

    # Determine full/half widths from the font itself
    full_width = half_width = None
    for cp, name in cmap.items():
        w = hmtx[name][0]
        if cp == 0x4E00:
            full_width = w
        elif cp == 0x0041:
            half_width = w
    if full_width is None or half_width is None:
        raise SystemExit("Error: could not determine full/half widths from font")

    print(f"full_width={full_width} half_width={half_width} ambiguous={args.ambiguous}")

    # Update family / subfamily / full / postscript names
    mode_label = "Half" if args.ambiguous == "half" else "Full"
    name_table = font["name"]
    family = None
    subfamily = None
    for rec in name_table.names:
        if rec.nameID == 1 and family is None:
            family = rec.toUnicode()
        elif rec.nameID == 2 and subfamily is None:
            subfamily = rec.toUnicode()
    if family is None or subfamily is None:
        raise SystemExit("Error: could not read family/subfamily names")

    new_family = f"{family}-EAW-{mode_label}"
    new_full = f"{new_family} {subfamily}"
    new_ps = f"{new_family.replace(' ', '')}-{subfamily.replace(' ', '')}"

    for nid in (1, 2, 3, 4, 6):
        name_table.removeNames(nameID=nid)
    for platformID, encodingID, langID in ((3, 1, 0x409), (1, 0, 0)):
        name_table.setName(new_family, 1, platformID, encodingID, langID)
        name_table.setName(subfamily, 2, platformID, encodingID, langID)
        name_table.setName(new_full, 3, platformID, encodingID, langID)
        name_table.setName(new_full, 4, platformID, encodingID, langID)
        name_table.setName(new_ps, 6, platformID, encodingID, langID)
    print(f"family={new_family!r} subfamily={subfamily!r} ps={new_ps!r}")

    changed = 0
    for cp, name in cmap.items():
        target = target_width(cp, args.ambiguous, full_width, half_width)
        if target is None:
            continue
        cur = hmtx[name][0]
        if cur == target:
            continue
        factor = target / cur

        glyph = glyf[name]
        if glyph.numberOfContours > 0:
            coords = glyph.coordinates
            for i, (x, y) in enumerate(coords):
                coords[i] = (round(x * factor), y)
            glyph.coordinates = coords
            glyph.recalcBounds(glyf)

        hmtx[name] = (target, hmtx[name][1])
        changed += 1

    print(f"Adjusted {changed} glyphs")
    font.save(args.output)


if __name__ == "__main__":
    main()
