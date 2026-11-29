# Terminal and status symbols

The build adds a small set of half-width terminal/status symbols that
M PLUS 1 Code does not have:

⏵ ▸ ▶ ● ⏺ ○ ⏴ ⏶ ⏷ ◂ ◀ → ✔ ✘ ✱ ✻ ⎿

They are centered on the Latin math axis so they line up with hyphen, greater
and bullet in terminals (the same midline those punctuation marks already use).

Without them, an app that falls back to another font for those codepoints can
sit the fallback on a different baseline. That is what happened in Rex with
Claude Code's auto-mode triangles (U+23F5 ⏵) and progress dots (U+25CF ●).

![Before and after: a Claude Code status line at 16px and 32px, with ⏵ and ● first falling back (sitting high) and then drawn in-font on the Latin math axis](baseline-before-after.png)
