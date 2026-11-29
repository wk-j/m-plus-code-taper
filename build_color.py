# /// script
# requires-python = ">=3.11"
# dependencies = ["fonttools>=4.53"]
# ///
"""Build the M PLUS Code Taper Color family (COLRv0, two-layer drop shadow).

Takes the existing monochrome Regular and Bold TTFs and writes a *separate*
family, "M PLUS Code Taper Color", so both can be installed at once.

Each base glyph that has outlines keeps those outlines for monochrome
fallback (terminals, most editors). A COLR v0 layer list is added:

  layer 0  shadow glyph (the outline shifted down-right)
  layer 1  the original glyph, painted with palette index 0xFFFF

0xFFFF is the CPAL "foreground" / current-text-color index. The main
layer therefore follows CSS ``color`` (or the app text color). Palettes
only change the shadow. Override the shadow in CSS with::

    @font-palette-values --custom {
      font-family: "M PLUS Code Taper Color";
      base-palette: 0;
      override-colors: 0 #ff6b00;
    }

Advance widths are left unchanged (the face stays monospaced). The
shadow may paint slightly outside the cell; that does not affect metrics.

Usage::

    uv run build.py m-plus-code-taper.toml          # if dist/ is empty
    uv run build_color.py
    uv run build_color.py --input-dir dist/MPLUSCodeTaper --output-dir fonts/color
"""

from __future__ import annotations

import argparse
import shutil
import subprocess
import sys
from pathlib import Path

from fontTools.colorLib.builder import ColorPaletteType, buildCOLR, buildCPAL
from fontTools.pens.ttGlyphPen import TTGlyphPen
from fontTools.ttLib import TTFont
from fontTools.ttLib.tables._g_l_y_f import flagOverlapSimple

FAMILY = "M PLUS Code Taper Color"
PS_PREFIX = "MPLUSCodeTaperColor"

# 4% of em (40 units at UPEM 1000): visible as a drop shadow but modest
# on the 500-unit Latin cell. Down-right in font space is (+dx, -dx).
OFFSET_RATIO = 0.04

# Palette index used by the shadow layer. The main layer uses 0xFFFF.
SHADOW_PALETTE_INDEX = 0
FOREGROUND_PALETTE_INDEX = 0xFFFF

# (name, hex, light-bg flag, dark-bg flag). Colors are opaque sRGB.
# The main glyph is not taken from these swatches; it follows text color.
PALETTES: list[tuple[str, str, bool, bool]] = [
    ("Default", "3D4A5C", True, False),   # steel ink; best on light grounds
    ("Warm", "C05621", True, True),       # burnt sienna
    ("Cool", "2A9BBE", True, True),       # bright teal; stays visible on dark
    ("Retro", "E23E6E", True, True),      # 80s magenta
]


def hex_to_rgba(hex_color: str) -> tuple[float, float, float, float]:
    h = hex_color.removeprefix("#")
    r, g, b = int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16)
    return (r / 255.0, g / 255.0, b / 255.0, 1.0)


def strip_overlap_simple_flags(font: TTFont) -> int:
    """Clear OVERLAP_SIMPLE (bit 6) on every simple-glyph point flag.

    The source M PLUS Code Taper TTFs set this bit on more than just the
    first flag. Chrome's bundled OpenType Sanitizer then rejects the file
    as a web font ("bit 6 must be set to zero"). Clearing the bit does
    not change outlines; it only drops a rasterizer hint. (Installed
    desktop fonts skip this check, which is why the monochrome face
    still works in ~/Library/Fonts.)
    """
    cleared = 0
    glyf = font["glyf"]
    for name in font.getGlyphOrder():
        glyph = glyf[name]
        flags = getattr(glyph, "flags", None)
        if glyph.isComposite() or not flags:
            continue
        changed = False
        for i, flag in enumerate(flags):
            if flag & flagOverlapSimple:
                flags[i] = flag & ~flagOverlapSimple
                changed = True
        if changed:
            cleared += 1
    return cleared


def has_outline(font: TTFont, name: str) -> bool:
    glyph = font["glyf"][name]
    if glyph.isComposite():
        return True
    return getattr(glyph, "numberOfContours", 0) not in (0, None)


def unique_shadow_name(base: str, taken: set[str], gid: int) -> str:
    candidate = f"{base}.shadow"
    if candidate not in taken and len(candidate) <= 31:
        return candidate
    # Stay within the conventional 31-character PostScript glyph-name limit
    # when the base name is already long.
    fallback = f"sh{gid:04X}"
    if fallback in taken:
        raise RuntimeError(f"shadow name collision: {fallback}")
    return fallback


def add_shadow_glyph(font: TTFont, base: str, shadow: str, dx: int, dy: int) -> None:
    pen = TTGlyphPen(font.getGlyphSet())
    pen.addComponent(base, (1, 0, 0, 1, dx, dy))
    glyph = pen.glyph()
    font["glyf"][shadow] = glyph
    glyph.recalcBounds(font["glyf"])

    advance, _lsb = font["hmtx"][base]
    font["hmtx"][shadow] = (advance, glyph.xMin)

    if "vmtx" in font:
        v_advance, tsb = font["vmtx"][base]
        # Shifting the outline down (dy < 0) increases the top side bearing.
        font["vmtx"][shadow] = (v_advance, tsb - dy)


def component_depth(glyf, name: str, cache: dict[str, int]) -> int:
    if name in cache:
        return cache[name]
    glyph = glyf[name]
    if not glyph.isComposite():
        cache[name] = 0
        return 0
    depth = 1 + max(
        (component_depth(glyf, c.glyphName, cache) for c in glyph.components),
        default=0,
    )
    cache[name] = depth
    return depth


def decomposed_counts(glyf, name: str) -> tuple[int, int]:
    """Return (points, contours) after flattening components."""
    glyph = glyf[name]
    if not glyph.isComposite():
        coords = getattr(glyph, "coordinates", None)
        n_points = len(coords) if coords is not None else 0
        n_contours = getattr(glyph, "numberOfContours", 0) or 0
        return n_points, n_contours
    points = contours = 0
    for comp in glyph.components:
        p, c = decomposed_counts(glyf, comp.glyphName)
        points += p
        contours += c
    return points, contours


def recalc_maxp(font: TTFont) -> None:
    glyf = font["glyf"]
    maxp = font["maxp"]
    names = font.getGlyphOrder()
    maxp.numGlyphs = len(names)

    max_points = max_contours = 0
    max_c_points = max_c_contours = max_c_elements = max_depth = 0
    cache: dict[str, int] = {}
    for name in names:
        glyph = glyf[name]
        if glyph.isComposite():
            max_c_elements = max(max_c_elements, len(glyph.components))
            max_depth = max(max_depth, component_depth(glyf, name, cache))
            pts, cts = decomposed_counts(glyf, name)
            max_c_points = max(max_c_points, pts)
            max_c_contours = max(max_c_contours, cts)
        else:
            coords = getattr(glyph, "coordinates", None)
            n_points = len(coords) if coords is not None else 0
            n_contours = getattr(glyph, "numberOfContours", 0) or 0
            max_points = max(max_points, n_points)
            max_contours = max(max_contours, n_contours)

    maxp.maxPoints = max_points
    maxp.maxContours = max_contours
    maxp.maxCompositePoints = max_c_points
    maxp.maxCompositeContours = max_c_contours
    maxp.maxComponentElements = max_c_elements
    maxp.maxComponentDepth = max_depth


def recalc_extents(font: TTFont) -> None:
    glyf = font["glyf"]
    hmtx = font["hmtx"]
    x_min, y_min = 10**9, 10**9
    x_max, y_max = -10**9, -10**9
    min_lsb, min_rsb, x_max_extent = 10**9, 10**9, -10**9

    v_min_tsb = v_min_bsb = 10**9
    y_max_extent = -10**9
    has_vmtx = "vmtx" in font

    for name in font.getGlyphOrder():
        glyph = glyf[name]
        if not glyph.isComposite() and getattr(glyph, "numberOfContours", 0) in (0, None):
            continue
        try:
            glyph.recalcBounds(glyf)
        except Exception:
            continue
        x_min = min(x_min, glyph.xMin)
        y_min = min(y_min, glyph.yMin)
        x_max = max(x_max, glyph.xMax)
        y_max = max(y_max, glyph.yMax)
        advance, _ = hmtx[name]
        min_lsb = min(min_lsb, glyph.xMin)
        min_rsb = min(min_rsb, advance - glyph.xMax)
        x_max_extent = max(x_max_extent, glyph.xMax)
        if has_vmtx:
            v_advance, _tsb = font["vmtx"][name]
            # Top side bearing is v-origin to yMax; we don't know the exact
            # origin, so derive from stored tsb when possible via yMax.
            tsb = _tsb
            bsb = (tsb + (glyph.yMax - glyph.yMin)) - v_advance
            v_min_tsb = min(v_min_tsb, tsb)
            v_min_bsb = min(v_min_bsb, -glyph.yMin if v_advance else tsb)
            y_max_extent = max(y_max_extent, glyph.yMax)

    font["head"].xMin = int(x_min)
    font["head"].yMin = int(y_min)
    font["head"].xMax = int(x_max)
    font["head"].yMax = int(y_max)
    font["hhea"].minLeftSideBearing = int(min_lsb)
    font["hhea"].minRightSideBearing = int(min_rsb)
    font["hhea"].xMaxExtent = int(x_max_extent)

    if has_vmtx:
        font["vhea"].numberOfVMetrics = font["maxp"].numGlyphs
        # Recompute min bearings from actual bounds relative to a 1000-unit
        # vertical advance is messy; keep original vhea typographic values
        # and only widen the extrema when the shadow exceeds them.
        font["vhea"].minTopSideBearing = min(
            font["vhea"].minTopSideBearing, int(v_min_tsb)
        )
        font["vhea"].minBottomSideBearing = min(
            font["vhea"].minBottomSideBearing, int(y_min)
        )
        font["vhea"].yMaxExtent = max(font["vhea"].yMaxExtent, int(y_max_extent))


def rewrite_names(font: TTFont, subfamily: str) -> None:
    full = f"{FAMILY} {subfamily}"
    ps = f"{PS_PREFIX}-{subfamily}"
    unique = f"1.100;{ps}"
    version = "Version 1.100"
    new_by_id = {
        1: FAMILY,
        3: unique,
        4: full,
        5: version,
        6: ps,
        16: FAMILY,
        18: full,
        21: FAMILY,
    }
    name = font["name"]
    seen = set()
    for rec in list(name.names):
        if rec.nameID in new_by_id:
            name.setName(
                new_by_id[rec.nameID],
                rec.nameID,
                rec.platformID,
                rec.platEncID,
                rec.langID,
            )
            seen.add((rec.nameID, rec.platformID, rec.platEncID, rec.langID))
    # Guarantee Windows Unicode English records for the key IDs,
    # even if the source omitted ID 5 on the Mac block only.
    for name_id, string in new_by_id.items():
        if name_id in (16, 18, 21):
            continue  # optional; only rewrite if already present
        if not any(rec.nameID == name_id for rec in name.names):
            name.setName(string, name_id, 3, 1, 0x409)


def add_palettes(font: TTFont) -> None:
    colors = [hex_to_rgba(hex_color) for _, hex_color, _, _ in PALETTES]
    # One entry per palette: the shadow swatch. The main layer uses 0xFFFF.
    palettes = [[color] for color in colors]
    types = []
    for _name, _hex, light, dark in PALETTES:
        flag = ColorPaletteType(0)
        if light:
            flag |= ColorPaletteType.USABLE_WITH_LIGHT_BACKGROUND
        if dark:
            flag |= ColorPaletteType.USABLE_WITH_DARK_BACKGROUND
        types.append(flag)
    labels = [name for name, *_ in PALETTES]
    font["CPAL"] = buildCPAL(
        palettes,
        paletteTypes=types,
        paletteLabels=labels,
        paletteEntryLabels=["Shadow"],
        nameTable=font["name"],
    )


def build_one(src: Path, dest: Path, offset_ratio: float) -> dict:
    font = TTFont(src)
    upem = font["head"].unitsPerEm
    dx = int(round(offset_ratio * upem))
    dy = -dx

    # Snapshot source advances for cmap-encoded glyphs before we add shadows.
    original_advances = {
        name: font["hmtx"][name][0] for name in font.getGlyphOrder()
    }
    source_names = list(font.getGlyphOrder())

    taken = set(source_names)
    color_glyphs: dict[str, list[tuple[str, int]]] = {}
    shadows: list[str] = []
    skipped = 0
    gid_by_name = {name: i for i, name in enumerate(source_names)}

    for name in source_names:
        if not has_outline(font, name):
            skipped += 1
            continue
        shadow = unique_shadow_name(name, taken, gid_by_name[name])
        taken.add(shadow)
        add_shadow_glyph(font, name, shadow, dx, dy)
        shadows.append(shadow)
        color_glyphs[name] = [
            (shadow, SHADOW_PALETTE_INDEX),
            (name, FOREGROUND_PALETTE_INDEX),
        ]

    font.setGlyphOrder(source_names + shadows)
    font["COLR"] = buildCOLR(color_glyphs, version=0)
    add_palettes(font)

    # Subfamily from the source name table (Regular / Bold).
    subfamily = font["name"].getName(2, 3, 1, 0x409)
    if subfamily is None:
        subfamily = font["name"].getName(2, 1, 0, 0)
    subfamily_str = subfamily.toUnicode() if subfamily else "Regular"
    rewrite_names(font, subfamily_str)

    recalc_maxp(font)
    recalc_extents(font)
    n_cleared = strip_overlap_simple_flags(font)

    dest.parent.mkdir(parents=True, exist_ok=True)
    font.save(dest)
    font.close()

    report = validate(src, dest, original_advances, dx)
    report.update(
        {
            "src": str(src),
            "dest": str(dest),
            "subfamily": subfamily_str,
            "dx": dx,
            "dy": dy,
            "shadows": len(shadows),
            "skipped_empty": skipped,
            "overlap_flags_cleared": n_cleared,
        }
    )
    return report


def validate(
    src: Path, dest: Path, original_advances: dict[str, int], dx: int
) -> dict:
    source = TTFont(src)
    built = TTFont(dest)
    problems: list[str] = []

    if "COLR" not in built:
        problems.append("missing COLR")
    else:
        if built["COLR"].version != 0:
            problems.append(f"COLR version is {built['COLR'].version}, expected 0")
        base_count = len(built["COLR"].ColorLayers)
        # fontTools may expose .ColorLayers as a dict
        layers = built["COLR"].ColorLayers
        sample_name = "A" if "A" in layers else next(iter(layers))
        sample = layers[sample_name]
        if len(sample) != 2:
            problems.append(f"{sample_name} has {len(sample)} layers, expected 2")
        else:
            if sample[0].colorID != SHADOW_PALETTE_INDEX:
                problems.append(
                    f"layer 0 colorID is {sample[0].colorID}, expected {SHADOW_PALETTE_INDEX}"
                )
            if sample[1].colorID != FOREGROUND_PALETTE_INDEX:
                problems.append(
                    f"layer 1 colorID is {sample[1].colorID}, expected 0xFFFF"
                )
            if sample[1].name != sample_name:
                problems.append(
                    f"layer 1 glyph is {sample[1].name}, expected {sample_name}"
                )

    if "CPAL" not in built:
        problems.append("missing CPAL")
    else:
        cpal = built["CPAL"]
        if len(cpal.palettes) != len(PALETTES):
            problems.append(
                f"CPAL has {len(cpal.palettes)} palettes, expected {len(PALETTES)}"
            )
        for i, palette in enumerate(cpal.palettes):
            if len(palette) != 1:
                problems.append(f"palette {i} has {len(palette)} entries, expected 1")

    if built["post"].isFixedPitch != 1:
        problems.append("post.isFixedPitch is not 1")

    family = built["name"].getName(1, 3, 1, 0x409)
    ps = built["name"].getName(6, 3, 1, 0x409)
    if family is None or family.toUnicode() != FAMILY:
        problems.append(f"name ID 1 is {family}, expected {FAMILY!r}")
    if ps is None or not ps.toUnicode().startswith(PS_PREFIX + "-"):
        problems.append(f"name ID 6 is {ps}, expected {PS_PREFIX}-...")

    # Advances of every original glyph must be unchanged (shadow copies
    # share the same width; new names are not in this dict comparison).
    changed = []
    for name, width in original_advances.items():
        got = built["hmtx"][name][0]
        if got != width:
            changed.append((name, width, got))
        if len(changed) >= 8:
            break
    if changed:
        problems.append(f"advance widths changed: {changed}")

    # Monospace histogram for encoded (cmap) glyphs should match the source.
    def cmap_widths(font: TTFont) -> dict[int, int]:
        cmap = font.getBestCmap() or {}
        counts: dict[int, int] = {}
        for gname in set(cmap.values()):
            w = font["hmtx"][gname][0]
            counts[w] = counts.get(w, 0) + 1
        return counts

    if cmap_widths(source) != cmap_widths(built):
        problems.append(
            f"cmap advance histogram changed: {cmap_widths(source)} -> {cmap_widths(built)}"
        )

    # A.shadow should exist and be offset by dx.
    if "A" in built["glyf"] and has_outline(built, "A"):
        shadow_name = built["COLR"].ColorLayers["A"][0].name
        built["glyf"][shadow_name].recalcBounds(built["glyf"])
        built["glyf"]["A"].recalcBounds(built["glyf"])
        if built["glyf"][shadow_name].xMin != built["glyf"]["A"].xMin + dx:
            problems.append(
                "A shadow xMin is not original xMin + dx "
                f"({built['glyf'][shadow_name].xMin} vs "
                f"{built['glyf']['A'].xMin + dx})"
            )

    source.close()
    n_glyphs = built["maxp"].numGlyphs
    colr_bases = len(built["COLR"].ColorLayers) if "COLR" in built else 0
    palettes = len(built["CPAL"].palettes) if "CPAL" in built else 0
    built.close()

    ots = run_ots(dest)
    if ots is not None:
        report_ok, ots_msg = ots
        if not report_ok:
            src_ots = run_ots(src)
            # The source M PLUS Code Taper TTFs already trip ots-sanitize
            # (OVERLAP_SIMPLE glyph flags). Only fail when the color font
            # introduces a *new* error.
            if src_ots is not None and not src_ots[0] and _ots_core(src_ots[1]) == _ots_core(ots_msg):
                ots_msg = f"same pre-existing source error: {ots_msg}"
            else:
                problems.append(f"ots-sanitize: {ots_msg}")
    else:
        ots_msg = "not installed"

    return {
        "ok": not problems,
        "problems": problems,
        "numGlyphs": n_glyphs,
        "colr_bases": colr_bases,
        "palettes": palettes,
        "ots": ots_msg,
    }


def _ots_core(msg: str) -> str:
    """Normalize ots output so we can compare source vs color fonts."""
    lines = []
    for line in msg.splitlines():
        # Drop the file-level footer; keep the parse errors.
        if line.startswith("Failed to sanitize") or line.startswith("exit "):
            continue
        lines.append(line)
    return "\n".join(lines).strip()


def run_ots(path: Path) -> tuple[bool, str] | None:
    exe = shutil.which("ots-sanitize") or shutil.which("ot-sanitise")
    if not exe:
        return None
    proc = subprocess.run(
        [exe, str(path)], capture_output=True, text=True, check=False
    )
    msg = "\n".join(
        part for part in (proc.stderr.strip(), proc.stdout.strip()) if part
    ) or f"exit {proc.returncode}"
    return (proc.returncode == 0, msg)


def find_inputs(input_dir: Path) -> list[Path]:
    files = sorted(input_dir.glob("MPLUSCodeTaper-*.ttf"))
    # Ignore any color fonts accidentally dropped in the same folder.
    files = [p for p in files if "Color" not in p.name]
    if not files:
        raise SystemExit(
            f"No MPLUSCodeTaper-*.ttf files in {input_dir}. "
            "Build them first with: uv run build.py m-plus-code-taper.toml"
        )
    return files


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--input-dir",
        type=Path,
        default=Path("dist/MPLUSCodeTaper"),
        help="directory with MPLUSCodeTaper-Regular.ttf and -Bold.ttf",
    )
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=Path("fonts/color"),
        help="directory for the Color family TTFs",
    )
    parser.add_argument(
        "--offset-ratio",
        type=float,
        default=OFFSET_RATIO,
        help="shadow offset as a fraction of em (default: 0.04)",
    )
    args = parser.parse_args(argv)

    reports = []
    for src in find_inputs(args.input_dir):
        sub = src.stem.split("-", 1)[1]  # Regular / Bold
        dest = args.output_dir / f"{PS_PREFIX}-{sub}.ttf"
        print(f"Building {dest} from {src} ...")
        report = build_one(src, dest, args.offset_ratio)
        reports.append(report)
        status = "OK" if report["ok"] else "FAIL"
        ots_one_line = report["ots"].splitlines()[0] if report["ots"] else ""
        print(
            f"  {status}  {report['subfamily']}: "
            f"{report['colr_bases']} color glyphs, "
            f"{report['shadows']} shadows, "
            f"{report['skipped_empty']} empty skipped, "
            f"offset=({report['dx']},{report['dy']}), "
            f"glyphs={report['numGlyphs']}, "
            f"ots={ots_one_line}"
        )
        if report["ots"] and "\n" in report["ots"]:
            for line in report["ots"].splitlines()[1:]:
                print(f"    ots: {line}")
        for problem in report["problems"]:
            print(f"    - {problem}")

    if any(not r["ok"] for r in reports):
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
