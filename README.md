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

Then pick **M PLUS Code Taper**. Or download the `.ttf` files from the latest
[Release](https://github.com/wk-j/m-plus-code-taper/releases/latest) and copy them into `~/Library/Fonts`.

## Color variant

A separate family, **M PLUS Code Taper Color**, adds a two-layer COLRv0 drop shadow and installs alongside the monochrome face.

```sh
brew install --cask wk-j/tap/font-m-plus-code-taper-color
```

Use the monochrome family for code in editors and terminals. Details, palettes, CSS and how to build it are in [docs/color.md](docs/color.md).

## Build

Needs [uv](https://docs.astral.sh/uv/) (installs Python 3.11+ and fontTools from the script's inline metadata).

```sh
uv run build.py m-plus-code-taper.toml
```

Output: `dist/MPLUSCodeTaper/MPLUSCodeTaper-{Regular,Bold}.ttf`.
Install by copying them into `~/Library/Fonts`, then pick **M PLUS Code Taper** in your editor or terminal.
To build the Color family, see [docs/color.md](docs/color.md).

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
