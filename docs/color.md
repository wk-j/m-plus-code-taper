# M PLUS Code Taper Color

A separate family, **M PLUS Code Taper Color**, adds a two-layer COLRv0 drop
shadow. It installs alongside the monochrome face (different name-table IDs and
PostScript names: `MPLUSCodeTaperColor-Regular` / `-Bold`).

```sh
brew install --cask wk-j/tap/font-m-plus-code-taper-color
```

Then pick **M PLUS Code Taper Color**. Or download the Color `.ttf` files from
the latest [Release](https://github.com/wk-j/m-plus-code-taper/releases/latest)
and copy them into `~/Library/Fonts`.

![M PLUS Code Taper Color specimen: Regular and Bold, a code sample, and the Default, Warm, Cool and Retro shadow palettes](color-preview.png)

Open [color-specimen.html](color-specimen.html) in a browser to preview the
fonts and palettes.

## Layers and metrics

Each glyph with outlines keeps those outlines for monochrome fallback, then
gains two COLR layers:

1. A shadow glyph, the same outline offset **40 units (4% of em) down-right**.
2. The original glyph, painted with CPAL index `0xFFFF` (the current text
   color). In CSS this follows `color`.

Advance widths are unchanged, so the face stays monospaced. The shadow may
paint slightly outside the cell; that does not affect metrics. Empty glyphs
(`space`, `uni00A0`, `uni3000`) have no layers.

## Palettes

Palettes change only the shadow (palette entry 0, labeled Shadow):

| Palette  | Shadow   | Notes                                      |
|----------|----------|--------------------------------------------|
| Default  | `#3D4A5C` | Steel ink; flagged for light backgrounds  |
| Warm     | `#C05621` | Burnt sienna                               |
| Cool     | `#2A9BBE` | Teal; stays visible on dark grounds        |
| Retro    | `#E23E6E` | 80s magenta                                |

## CSS

```css
@font-palette-values --warm {
  font-family: "M PLUS Code Taper Color";
  base-palette: 1; /* 0 Default, 1 Warm, 2 Cool, 3 Retro */
}
.sample {
  font-family: "M PLUS Code Taper Color";
  font-palette: --warm;
  color: #1a1c1f; /* paints the main layer */
}

/* Custom shadow, still following text color for the main glyph: */
@font-palette-values --custom {
  font-family: "M PLUS Code Taper Color";
  base-palette: 0;
  override-colors: 0 #ff6b00;
}
```

Safari, Chrome, Edge and Firefox all paint COLRv0. Palettes are selected
with CSS `font-palette` / `@font-palette-values`.

## Use the mono family for code

Use the monochrome family **M PLUS Code Taper** for code in editors and
terminals. Some of them (including Zed and Rex) draw every COLR layer in
the syntax / text color and ignore the CPAL palette, so the Color family's
shadow shows up as a same-color jagged offset at the bottom-right.
**M PLUS Code Taper Color** is for the web and for design apps that honor
COLR palettes (Figma, browsers with `font-palette`).

Terminals and most code editors otherwise ignore COLR and show the
monochrome fallback (the original outlines, no shadow).

## Build

Built files live in `fonts/color/`. After the monochrome fonts are in
`dist/MPLUSCodeTaper/` (`uv run build.py m-plus-code-taper.toml`, or the TTFs
from a Release):

```sh
uv run build_color.py
```

Output: `fonts/color/MPLUSCodeTaperColor-{Regular,Bold}.ttf`.

`build.py` and `build_color.py` clear the `OVERLAP_SIMPLE` glyf flag
inherited from the source so both families pass Chrome's OpenType
Sanitizer and work as web fonts.
