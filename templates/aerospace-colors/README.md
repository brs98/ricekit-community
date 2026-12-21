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

With `--aerospace-startup`, the bar and border scripts do nothing at AeroSpace
startup unless their RiceKit config is enabled, so a look you turned off in
RiceKit does not come back when AeroSpace opens. RiceKit's Turn off look also
removes the unchanged starter before AeroSpace quits; AeroSpace then reloads a
config without `start-at-login` and takes itself out of Login Items.

If you already have an AeroSpace config, RiceKit leaves it alone. Add this to
your existing file instead:

```toml
after-startup-command = [
  'exec-and-forget /bin/bash "$HOME/.config/aerospace/ricekit-borders.sh" --aerospace-startup'
]

# Lets the RiceKit SketchyBar bar highlight the focused workspace at once.
exec-on-workspace-change = [
  '/bin/bash', '-c',
  'for bin in /opt/homebrew/bin/sketchybar /usr/local/bin/sketchybar; do [ -x "$bin" ] && exec "$bin" --trigger aerospace_workspace_change FOCUSED_WORKSPACE="$AEROSPACE_FOCUSED_WORKSPACE"; done; exit 0',
]
```

TOML allows each key once. If your config already has
`exec-on-workspace-change` or `after-startup-command`, add the commands to the
existing entry instead of adding a second one; AeroSpace refuses a config with a
duplicate key.

### Updating from an earlier starter

Setup never overwrites an existing `~/.aerospace.toml`. While a starter from an
earlier version is unchanged, replace it with the current one:

```bash
ricekit config setup aerospace-colors --restore
ricekit config setup aerospace-colors --apply
aerospace reload-config
```

If you edited it, make the changes by hand: set `outer.top = 36` under
`[gaps]`, and add the `exec-on-workspace-change` entry above.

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
workspace. The starter's `outer.top = 36` fits both states: 26pt for the bar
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
