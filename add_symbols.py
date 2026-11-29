# /// script
# requires-python = ">=3.11"
# dependencies = ["fonttools>=4.53"]
# ///
"""Add half-width terminal/status symbols and clear OVERLAP_SIMPLE flags.

M PLUS 1 Code (and therefore M PLUS Code Taper) has no Geometric Shapes or
media-control triangles. Terminals that try to draw Claude Code's ⏵ (U+23F5),
▸, ▶ or ● fall back to another font; some renderers (Rex) then sit that
fallback on a different baseline. This module draws those glyphs, plus a
small set of neighbouring Claude Code / media symbols, at advance 500,
centered on this family's Latin math axis (y=290, the midline of hyphen,
greater, and bullet).

Existing outlines (including period and colon, which match the source) are
not touched. Vertical metrics are not touched.
"""

from __future__ import annotations

import math
from fontTools.pens.ttGlyphPen import TTGlyphPen
from fontTools.ttLib import TTFont
from fontTools.ttLib.tables._g_l_y_f import flagOverlapSimple

# Midline of hyphen / greater / bullet in M PLUS Code Taper (UPEM 1000).
MATH_AXIS = 290
CELL = 500
V_ADVANCE = 1000  # typo/hhea ascent, used as the vertical origin


def add_terminal_symbols(font: TTFont, style: str) -> int:
    """Insert missing status-line symbols. Returns the number added."""
    bold = style.lower().startswith("bold")
    stroke = 110 if bold else 72
    cmap = font.getBestCmap() or {}
    added = 0
    for cp, name, drawer in _symbol_specs(stroke):
        if cp in cmap:
            continue
        if name in font.getGlyphOrder():
            # Name taken (shouldn't happen); still map the codepoint if needed.
            _map_cmap(font, cp, name)
            continue
        pen = TTGlyphPen(None)
        drawer(pen)
        glyph = pen.glyph()
        # glyf.__setitem__ appends the name to glyphOrder; don't add it twice.
        font["glyf"][name] = glyph
        glyph.recalcBounds(font["glyf"])
        font["hmtx"][name] = (CELL, int(glyph.xMin))
        if "vmtx" in font:
            font["vmtx"][name] = (V_ADVANCE, int(V_ADVANCE - glyph.yMax))
        _map_cmap(font, cp, name)
        cmap[cp] = name
        added += 1
    font["maxp"].numGlyphs = len(font.getGlyphOrder())
    if added and "OS/2" in font:
        font["OS/2"].recalcUnicodeRanges(font)
        if hasattr(font["OS/2"], "recalcCodePageRanges"):
            font["OS/2"].recalcCodePageRanges(font)
    return added


def strip_overlap_simple_flags(font: TTFont) -> int:
    """Clear OVERLAP_SIMPLE (bit 6) on every simple-glyph point flag.

    The source M PLUS 1 Code TTFs set this bit on more than just the first
    flag. Chrome's OpenType Sanitizer then rejects the file as a web font.
    Clearing the bit does not change outlines.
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


def _map_cmap(font: TTFont, cp: int, name: str) -> None:
    for table in font["cmap"].tables:
        if table.isUnicode():
            table.cmap[cp] = name


def _symbol_specs(stroke: int):
    cx, cy = CELL / 2, MATH_AXIS
    # Filled triangles: small / medium / large, plus left and vertical media set.
    return [
        (0x25B8, "uni25B8", lambda p: _triangle(p, cx, cy, 270, 320, 0)),      # ▸
        (0x23F5, "uni23F5", lambda p: _triangle(p, cx, cy, 340, 400, 0)),      # ⏵
        (0x25B6, "uni25B6", lambda p: _triangle(p, cx, cy, 400, 480, 0)),      # ▶
        (0x25C2, "uni25C2", lambda p: _triangle(p, cx, cy, 270, 320, 180)),    # ◂
        (0x23F4, "uni23F4", lambda p: _triangle(p, cx, cy, 340, 400, 180)),    # ⏴
        (0x25C0, "uni25C0", lambda p: _triangle(p, cx, cy, 400, 480, 180)),    # ◀
        (0x23F6, "uni23F6", lambda p: _triangle(p, cx, cy, 340, 400, 90)),     # ⏶
        (0x23F7, "uni23F7", lambda p: _triangle(p, cx, cy, 340, 400, -90)),    # ⏷
        (0x25CF, "uni25CF", lambda p: _circle(p, cx, cy, 170)),                # ●
        (0x23FA, "uni23FA", lambda p: _circle(p, cx, cy, 170)),                # ⏺
        (0x25CB, "uni25CB", lambda p: _ring(p, cx, cy, 170, stroke)),          # ○
        (0x2192, "uni2192", lambda p: _arrow_right(p, cx, cy, stroke)),        # →
        (0x23BF, "uni23BF", lambda p: _corner_bottom_left(p, stroke)),         # ⎿
        (0x2714, "uni2714", lambda p: _check(p, cx, cy, stroke)),              # ✔
        (0x2718, "uni2718", lambda p: _ballot_x(p, cx, cy, stroke)),           # ✘
        (0x2731, "uni2731", lambda p: _asterisk(p, cx, cy, 6, 210, stroke)),   # ✱
        (0x273B, "uni273B", lambda p: _asterisk(p, cx, cy, 8, 200, stroke)),   # ✻
    ]


def _rotate(x: float, y: float, cx: float, cy: float, deg: float) -> tuple[float, float]:
    rad = math.radians(deg)
    c, s = math.cos(rad), math.sin(rad)
    dx, dy = x - cx, y - cy
    return (cx + c * dx - s * dy, cy + s * dx + c * dy)


def _triangle(pen: TTGlyphPen, cx: float, cy: float, width: float, height: float, deg: float) -> None:
    # Clockwise, tip along +x before rotation. deg 0 = right, 90 = up, 180 = left, -90 = down.
    tip = (cx + width / 2, cy)
    back_top = (cx - width / 2, cy + height / 2)
    back_bot = (cx - width / 2, cy - height / 2)
    pts = [_rotate(x, y, cx, cy, deg) for x, y in (tip, back_bot, back_top)]
    pen.moveTo(_i(pts[0]))
    pen.lineTo(_i(pts[1]))
    pen.lineTo(_i(pts[2]))
    pen.closePath()


# Off-curve distance for a 90° quadratic arc that hits the true circle at 45°.
_QK = 2 ** 0.5 - 0.5  # ≈ 0.914213562


def _circle(pen: TTGlyphPen, cx: float, cy: float, r: float) -> None:
    # 4 quadratic arcs, clockwise from the top. No cubic flags (OTS rejects bit 7).
    k = _QK * r
    pen.moveTo(_i((cx, cy + r)))
    pen.qCurveTo(_i((cx + k, cy + k)), _i((cx + r, cy)))
    pen.qCurveTo(_i((cx + k, cy - k)), _i((cx, cy - r)))
    pen.qCurveTo(_i((cx - k, cy - k)), _i((cx - r, cy)))
    pen.qCurveTo(_i((cx - k, cy + k)), _i((cx, cy + r)))
    pen.closePath()


def _ring(pen: TTGlyphPen, cx: float, cy: float, r: float, stroke: int) -> None:
    _circle(pen, cx, cy, r)
    # Hole is counter-clockwise so it cuts out.
    inner = max(r - stroke, r * 0.45)
    k = _QK * inner
    pen.moveTo(_i((cx, cy + inner)))
    pen.qCurveTo(_i((cx - k, cy + k)), _i((cx - inner, cy)))
    pen.qCurveTo(_i((cx - k, cy - k)), _i((cx, cy - inner)))
    pen.qCurveTo(_i((cx + k, cy - k)), _i((cx + inner, cy)))
    pen.qCurveTo(_i((cx + k, cy + k)), _i((cx, cy + inner)))
    pen.closePath()


def _capsule(pen: TTGlyphPen, x1: float, y1: float, x2: float, y2: float, width: float) -> None:
    """Filled thick stroke with square caps, all on-curve points."""
    dx, dy = x2 - x1, y2 - y1
    length = math.hypot(dx, dy) or 1.0
    ux, uy = dx / length, dy / length
    px, py = -uy, ux
    hw = width / 2
    # Extend each end by hw so the cap is square, then a 4-point rectangle.
    e1x, e1y = x1 - ux * hw, y1 - uy * hw
    e2x, e2y = x2 + ux * hw, y2 + uy * hw
    a = (e1x + px * hw, e1y + py * hw)
    b = (e2x + px * hw, e2y + py * hw)
    c = (e2x - px * hw, e2y - py * hw)
    d = (e1x - px * hw, e1y - py * hw)
    pen.moveTo(_i(a))
    pen.lineTo(_i(b))
    pen.lineTo(_i(c))
    pen.lineTo(_i(d))
    pen.closePath()


def _arrow_right(pen: TTGlyphPen, cx: float, cy: float, stroke: int) -> None:
    # Shaft plus a triangular head, overall about 400 units wide.
    head_w, head_h = 150, 260
    tip_x = cx + 200
    base_x = tip_x - head_w
    _capsule(pen, cx - 200, cy, base_x - 8, cy, stroke)
    pen.moveTo(_i((tip_x, cy)))
    pen.lineTo(_i((base_x, cy - head_h / 2)))
    pen.lineTo(_i((base_x, cy + head_h / 2)))
    pen.closePath()


def _corner_bottom_left(pen: TTGlyphPen, stroke: int) -> None:
    # Latin-aligned ⎿: vertical along the left, hook to the right at the baseline.
    # Sits on the same scale as lowercase (y=0..x-height), not the box-drawing box.
    x = 160
    y0, y1 = 0, 520
    _capsule(pen, x, y0, x, y1, stroke)
    _capsule(pen, x, y0, 400, y0, stroke)


def _check(pen: TTGlyphPen, cx: float, cy: float, stroke: int) -> None:
    # Short southwest stroke, long northeast stroke, like a handwritten tick.
    _capsule(pen, cx - 160, cy + 10, cx - 40, cy - 140, stroke)
    _capsule(pen, cx - 40, cy - 140, cx + 180, cy + 180, stroke)


def _ballot_x(pen: TTGlyphPen, cx: float, cy: float, stroke: int) -> None:
    s = 160
    _capsule(pen, cx - s, cy - s, cx + s, cy + s, stroke)
    _capsule(pen, cx - s, cy + s, cx + s, cy - s, stroke)


def _asterisk(pen: TTGlyphPen, cx: float, cy: float, rays: int, radius: float, stroke: int) -> None:
    for i in range(rays):
        ang = math.radians(90 + i * (180 / rays))  # opposite rays share a segment
        # Draw each pair once: only the first half of the angles, full diameter.
        if i >= rays / 2:
            continue
        dx = math.cos(ang) * radius
        dy = math.sin(ang) * radius
        _capsule(pen, cx - dx, cy - dy, cx + dx, cy + dy, stroke)


def _i(pt: tuple[float, float]) -> tuple[int, int]:
    return (int(round(pt[0])), int(round(pt[1])))


def main() -> int:
    import argparse
    import sys

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("fonts", nargs="+", type=str)
    parser.add_argument("--style", default="", help="Regular or Bold; inferred from the filename if omitted")
    args = parser.parse_args()
    for path in args.fonts:
        font = TTFont(path)
        style = args.style
        if not style:
            lower = path.lower()
            style = "Bold" if "bold" in lower else "Regular"
        n = add_terminal_symbols(font, style)
        c = strip_overlap_simple_flags(font)
        font.save(path)
        font.close()
        print(f"{path}: added {n} symbols, cleared OVERLAP_SIMPLE on {c} glyphs")
    return 0


if __name__ == "__main__":
    import sys
    sys.exit(main())
