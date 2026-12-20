<div align="center">
<img src="https://raw.githubusercontent.com/brs98/ricekit-community/main/assets/ricekit.png" width="100" alt="logo" />
<h2>Ricekit palette JSON export</h2>
</div>

### Usage

Enable this template and apply a RiceKit theme. RiceKit writes the fully resolved palette to `~/.config/ricekit/exports/palette.json` on every apply, so scripts, status bars, and tools without a dedicated template can read the current colors.

```sh
jq -r '.colors.accent' ~/.config/ricekit/exports/palette.json
jq -r '.ansi[4]' ~/.config/ricekit/exports/palette.json   # ANSI blue
```

### Format

```json
{
  "generator": "ricekit",
  "format_version": 1,
  "colors": {
    "foreground": "#c0caf5",
    "background": "#1a1b26",
    "accent": "#7aa2f7",
    "...": "..."
  },
  "ansi": ["#15161e", "#f7768e", "..."]
}
```

- `colors` has every palette variable by its template name: the 18 ANSI colors (`foreground`, `background`, `black` … `bright_white`), the semantic colors (`accent`, `error`, `warning`, `success`, `info`, `surface`, `border`, `muted`), and the derived slots (`muted_foreground`, `primary_foreground`, `destructive_foreground`, `accent_surface`, `chart_1` … `chart_5`).
- `ansi` is the 16 terminal colors in index order (0 = `black` … 15 = `bright_white`).
- Values are lowercase `#rrggbb` hex strings (or `#rrggbbaa` if the theme declares alpha).
- The export holds colors only. Config templates cannot read the theme name or the dark/light variant, so neither is included.
