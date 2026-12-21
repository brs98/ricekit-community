<div align="center">
<img src="https://raw.githubusercontent.com/brs98/ricekit-community/main/assets/ricekit.png" width="100" alt="logo" />
<h2>Ricekit for <a href="https://github.com/FelixKratz/SketchyBar" rel="noreferrer noopener" target="_blank">SketchyBar</a></h2>
</div>

### Install and setup

Install SketchyBar from its official Homebrew tap:

```bash
brew trust --formula felixkratz/formulae/sketchybar 2>/dev/null
brew install FelixKratz/formulae/sketchybar
```

Homebrew 7 and newer refuse to install formulae from a third-party tap until
you trust them. RiceKit trusts only the one reviewed formula, not the whole tap. Older Homebrew has no `brew trust` command, so its error is
silenced and the install line works on both.

Review and apply the setup shown by RiceKit. On a clean Mac, RiceKit previews
and creates a small starter at `~/.config/sketchybar/sketchybarrc` that only
sources two RiceKit-generated files: `colors.sh` (the palette) and
`ricekit-bar.sh` (the bar). If that file already contains a shell or
Lua/SbarLua configuration, RiceKit does not modify it. The setup view instead
gives manual instructions for integrating the generated
`~/.config/sketchybar/colors.sh` using the existing configuration's language.

### The bar

`ricekit-bar.sh` recreates Omarchy's default top bar as closely as macOS
allows. RiceKit rewrites it on every theme apply, so template updates reach
your bar without another setup step.

| Part | What it shows | Mouse |
|---|---|---|
| `rk_` mark (left) | RiceKit's mark, in place of Omarchy's logo | Left: open RiceKit. Right: new Terminal window |
| Workspaces (left) | AeroSpace workspaces 1-5, plus 6-9 while they hold windows. Empty ones are dimmed; the focused one shows its layout (square = tiles, circle = accordion) | Click: focus. Click the focused one: switch tiles/accordion. Scroll: previous/next |
| Clock (center) | `Sunday 14:05` | Left: open Calendar. Right: toggle `20 December W51 2026` |
| Volume (right) | Speaker level, or muted | Left: Sound settings. Right: mute. Scroll: volume ±5% |
| Network (right) | Wi-Fi, Ethernet or offline | Left: Wi-Fi or Network settings |
| Battery (right) | Level, or charging; hidden on Macs without a battery | Left: Battery settings. Right: toggle the percentage |

The bar is transparent and 26pt tall. Its spacing follows Omarchy's bar and is
measured between visible glyphs rather than item boxes: neighbouring
workspaces and status icons sit about 15pt apart, and both ends of the bar
keep 7.5pt. Status icons are sized from their own glyph, so the gaps stay even
when the volume, network or battery icon changes shape, and icons are
centered on the same line as the text. Text and icons use
the theme foreground with a soft shadow. Like Omarchy, the bar samples the
wallpaper under each group of items: where the foreground would be hard to
read, that group gets a soft backdrop in the theme background, and elsewhere
the bar stays clear. It re-checks every 15 seconds, so a new wallpaper is
picked up without a reload.

Icons are SF Symbols. macOS draws them into small PNG files under
`~/.cache/ricekit/sketchybar-icons/` the first time a theme's colors are used
(`ricekit-bar-icons.js`, run with the built-in `osascript`), so no font has to
be installed. Labels use the system's SF Mono.

Workspace highlighting follows AeroSpace instantly when `~/.aerospace.toml`
sends SketchyBar an `aerospace_workspace_change` event. The aerospace-colors
starter does; for an existing AeroSpace config, see that template's setup
steps. Without the hook, the bar catches up within a few seconds.

To add your own items, put them in `sketchybarrc` after the line that sources
`ricekit-bar.sh`. To change the RiceKit bar itself, copy `ricekit-bar.sh` to a
file of your own and source that instead: RiceKit rewrites the original.

### Updating from the old starter

sketchybar-colors 1.2 and earlier created a starter with two items, "RiceKit"
and "Theme active". Setup never overwrites an existing file, so that starter
keeps the old bar. While it is unchanged, replace it with the current one:

```bash
ricekit config setup sketchybar-colors --restore
ricekit config setup sketchybar-colors --apply
```

Then apply a theme. If you edited the old starter, delete its `--bar`,
`--default`, `ricekit.brand` and `ricekit.status` commands and its final
`--update`, and add `. "$CONFIG_DIR/ricekit-bar.sh"` on the line after the one
that sources `colors.sh`.

### Menu bar

The bar sits below the macOS menu bar (`topmost=off`), so app menus stay
reachable; with an auto-hiding menu bar, SketchyBar uses the top edge instead.
In your own items, use `LABEL_COLOR` from `colors.sh` for text drawn on the
bar, and `ITEM_LABEL_COLOR` for text drawn on `ITEM_BG_COLOR` (black or white,
whichever is readable on the theme's accent).

On each theme apply, RiceKit resolves SketchyBar from the standard Apple
Silicon and Intel Homebrew paths (then `PATH`). When SketchyBar is already
running the RiceKit bar from the unchanged starter, RiceKit recolors it in
place (`ricekit-bar-recolor.sh`): it renders the new theme's icons if they are
not cached yet, recolors every RiceKit item in one SketchyBar call, and reruns
the item scripts. That takes a fraction of a second, against about a second
for a full reload. All theme colors live in `ricekit-bar-theme.sh`, which both
the full build and the recolor use. In every other case (SketchyBar not
running, a starter with items of your own, a config of your own, a bar built
from an older `ricekit-bar.sh`, or a failed recolor) RiceKit starts or reloads
SketchyBar and waits for a bounded `sketchybar --query bar` check. Missing
binaries, failed reloads, and an unresponsive bar are reported as apply errors
rather than success.

The RiceKit bar uses ordinary items and requires no Screen Recording
permission. SketchyBar's optional `alias` component mirrors items from the
macOS menu bar and does require Screen Recording; grant it only if you add
aliases. No Input Monitoring permission is part of this setup.

Upstream references: [installation](https://felixkratz.github.io/SketchyBar/setup),
[queries](https://felixkratz.github.io/SketchyBar/config/querying), and
[alias permissions](https://felixkratz.github.io/SketchyBar/config/components#item-alias----mirror-items-of-the-original-macos-status-bar-into-sketchybar).
