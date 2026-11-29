# M PLUS Code Taper

![M PLUS Code Taper preview: Regular alphabet, Bold code sample, and M PLUS 1 Code vs M PLUS Code Taper](docs/preview.png)

A monospaced coding font: M PLUS 1 Code by the M+ FONTS Project, with stems that narrow toward their free ends.
Two styles: Regular and Bold. Latin letters, digits, punctuation and symbols (and Vietnamese) are tapered;
Japanese kana and kanji, arrows, math and box drawing stay as they are.
Latin keeps its half-width cell and Japanese its full-width (two-cell) cell, like the original.

The build also adds a small set of half-width terminal/status symbols that
M PLUS 1 Code does not have (⏵ ▸ ▶ ● ⏺ ○ ⏴ ⏶ ⏷ ◂ ◀ → ✔ ✘ ✱ ✻ ⎿), centered
on the Latin math axis so they line up with hyphen, greater and bullet in
terminals. Without them, an app that falls back to another font for those
codepoints can sit the fallback on a different baseline.

![Before and after: a Claude Code status line at 16px and 32px, with ⏵ and ● first falling back (sitting high) and then drawn in-font on the Latin math axis](docs/baseline-before-after.png)

## Install

```sh
brew install --cask wk-j/tap/font-m-plus-code-taper
```

Then pick **M PLUS Code Taper**. For the color family:

```sh
brew install --cask wk-j/tap/font-m-plus-code-taper-color
```

Then pick **M PLUS Code Taper Color**. Or download the `.ttf` files from the latest
[Release](https://github.com/wk-j/m-plus-code-taper/releases/latest) and copy them into `~/Library/Fonts`.

## Color variant (COLRv0)

A separate family, **M PLUS Code Taper Color**, adds a two-layer COLRv0 drop
shadow. It installs alongside the monochrome face (different name-table IDs and
PostScript names: `MPLUSCodeTaperColor-Regular` / `-Bold`).

```sh
brew install --cask wk-j/tap/font-m-plus-code-taper-color
```

![M PLUS Code Taper Color specimen: Regular and Bold, a code sample, and the Default, Warm, Cool and Retro shadow palettes](docs/color-preview.png)

Built files live in `fonts/color/`. After the monochrome fonts are in
`dist/MPLUSCodeTaper/` (`uv run build.py m-plus-code-taper.toml`, or the TTFs
from a Release):

```sh
uv run build_color.py
```

Output: `fonts/color/MPLUSCodeTaperColor-{Regular,Bold}.ttf`. Open
`docs/color-specimen.html` in a browser to preview them.

Each glyph with outlines keeps those outlines for monochrome fallback, then
gains two COLR layers:

1. A shadow glyph, the same outline offset **40 units (4% of em) down-right**.
2. The original glyph, painted with CPAL index `0xFFFF` (the current text
   color). In CSS this follows `color`.

Advance widths are unchanged, so the face stays monospaced. The shadow may
paint slightly outside the cell; that does not affect metrics. Empty glyphs
(`space`, `uni00A0`, `uni3000`) have no layers.

Palettes change only the shadow (palette entry 0, labeled Shadow):

| Palette  | Shadow   | Notes                                      |
|----------|----------|--------------------------------------------|
| Default  | `#3D4A5C` | Steel ink; flagged for light backgrounds  |
| Warm     | `#C05621` | Burnt sienna                               |
| Cool     | `#2A9BBE` | Teal; stays visible on dark grounds        |
| Retro    | `#E23E6E` | 80s magenta                                |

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

Limitations:

- Use the monochrome family **M PLUS Code Taper** for code in editors and
  terminals. Some of them (including Zed and Rex) draw every COLR layer in
  the syntax / text color and ignore the CPAL palette, so the Color family's
  shadow shows up as a same-color jagged offset at the bottom-right.
  **M PLUS Code Taper Color** is for the web and for design apps that honor
  COLR palettes (Figma, browsers with `font-palette`).
- Terminals and most code editors otherwise ignore COLR and show the
  monochrome fallback (the original outlines, no shadow).
- Safari, Chrome, Edge and Firefox all paint COLRv0. Palettes are selected
  with CSS `font-palette` / `@font-palette-values`.
- `build.py` and `build_color.py` clear the `OVERLAP_SIMPLE` glyf flag
  inherited from the source so both families pass Chrome's OpenType
  Sanitizer and work as web fonts.

## Build

Needs [uv](https://docs.astral.sh/uv/) (installs Python 3.11+ and fontTools from the script's inline metadata).

```sh
uv run build.py m-plus-code-taper.toml
# then, for the Color family:
uv run build_color.py
```

Output: `dist/MPLUSCodeTaper/MPLUSCodeTaper-{Regular,Bold}.ttf`.
Install by copying them into `~/Library/Fonts`, then pick **M PLUS Code Taper** in your editor or terminal.

The source is the variable `MPLUS1Code[wght].ttf` from [google/fonts](https://github.com/google/fonts/tree/main/ofl/mplus1code);
`build.py` pins `wght` to 400 and 700. Tune the look in `m-plus-code-taper.toml`: `taper.amount`
(0.35 subtle, 0.5 default, 0.65 near-pointed), `taper.length`, and `taper.max_end`.

## Download

GitHub Actions builds the fonts on every push to `main` and on pull requests.
Download them from the run's **Artifacts** section (`MPLUSCodeTaper`).
Push a tag such as `v1.0.0` to publish a Release with `MPLUSCodeTaper.zip` and the `.ttf` files attached:

```sh
git tag v1.0.0 && git push origin v1.0.0
```

## License

SIL Open Font License 1.1, see `OFL.txt`.
Copyright 2021 The M+ FONTS Project Authors (https://github.com/coz-m/MPLUS_FONTS).
M PLUS 1 Code has no Reserved Font Name. Modifications for M PLUS Code Taper are released under the same license.

- Keep `OFL.txt` and the copyright notice with any copy of the fonts.
- The fonts may be bundled with software, but not sold on their own.
