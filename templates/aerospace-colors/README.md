<div align="center">
<img src="https://raw.githubusercontent.com/brs98/ricekit-community/main/assets/ricekit.png" width="100" alt="logo" />
<h2>Ricekit for <a href="https://github.com/nikitabobko/AeroSpace" rel="noreferrer noopener" target="_blank">AeroSpace</a></h2>
</div>

### Usage

Install AeroSpace:

```bash
brew install --cask nikitabobko/tap/aerospace
```

Enable the config, then preview and apply its one-time setup:

```bash
ricekit config enable aerospace-colors
ricekit config setup aerospace-colors --dry-run
ricekit config setup aerospace-colors --apply
```

Setup creates a starter `~/.aerospace.toml` **only** when that file is missing
or empty. The starter uses AeroSpace's default `alt` bindings, leaves room for
the RiceKit SketchyBar starter, starts AeroSpace at login, and on startup runs
RiceKit's SketchyBar and border scripts when those configs are enabled.
`--restore` removes the starter while it is still unchanged.

If you already have an AeroSpace config, RiceKit leaves it alone. Add this to
your existing file instead:

```toml
after-startup-command = [
  'exec-and-forget /bin/bash "$HOME/.config/aerospace/ricekit-borders.sh"'
]
```

> AeroSpace refuses to start when both `~/.aerospace.toml` and
> `~/.config/aerospace/aerospace.toml` exist. If you keep your config at the
> XDG path, skip the automatic setup step.

Open AeroSpace once and grant it Accessibility permission. Only you can do
that step.

### Menu bar auto-hide

AeroSpace measures its gaps from the screen area that excludes a visible macOS
menu bar, but it reads that area only when it launches. When the menu bar
starts or stops hiding automatically (the Rosé Pine Tiling Rice can opt into
that, and `ricekit rice restore-menu-bar` reverses it), the next theme apply
relaunches a running AeroSpace once and moves every window back to its
workspace. The starter's `outer.top = 44` fits both states: 34pt for the bar
plus the usual 10pt gap, measured from the menu bar when it is visible and from
the top edge when it hides.

### Window borders

AeroSpace draws no borders. With
[JankyBorders](https://github.com/FelixKratz/JankyBorders) installed
(`brew trust --formula felixkratz/formulae/borders 2>/dev/null; brew install FelixKratz/formulae/borders`;
the trust step is required by Homebrew 7 and newer and silently skipped on older
Homebrew), every theme apply starts it or
live-updates the running instance with the theme's accent and border colors.
Without JankyBorders the script exits quietly.

Version 2.0.0 no longer kills and restarts `borders`, so this template can be
enabled together with `jankyborders-colors`. Both send the same palette.
