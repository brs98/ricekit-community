# Make and share your own

You can share two things you make with RiceKit, each as one file:

| | What it is | File |
| --- | --- | --- |
| **Theme** | Colors and wallpapers | `.ricetheme` |
| **Rice** | A whole desktop: theme, wallpaper, bar, window borders and tiling look | `.rice` |

Making, checking and sharing them is free. Using a theme is free too; using a
Rice needs a RiceKit license or the trial.

You don't have to write any code. The files at the end of this page are for
when you want more control.

## Share a theme

1. In RiceKit, open **Themes** and choose **New Theme**.
2. Search for a wallpaper, or choose **From a Picture…** for one of your own.
   RiceKit takes the colors from it.
3. Change any color you don't like, then save.
4. On the theme's page, choose **Share…** and pick a place for the file.

Send that file to anyone. They open it, see the colors and wallpapers, and
choose **Add**. Their desktop stays as it is until they use the theme.

## Share your desktop as a Rice

1. Set up your desktop the way you like it.
2. Open **Rices** and choose **Save My Desktop…**.
3. Give it a name, a description and your name.
4. In the **⋯** menu of your new Rice, choose **Save as File to Share…**.

RiceKit draws the picture of your Rice itself, so none of your open windows
end up in it.

What goes into the Rice: the theme and wallpaper, the look of the bar, borders
and tiling, whether the menu bar hides, and which apps are colored. What does
**not**: your keyboard shortcuts, your apps and your own files.

## Before you share

- **Wallpapers:** only include pictures you may pass on. RiceKit warns you about
  pictures from Wallhaven, because it can't know who owns them. Name the artist
  and the license in a file called `ATTRIBUTION.md`.
- **Your own screenshots:** check them for names, messages and file names.
- **Try it:** open the file yourself, or send it to a friend first.

## Get your theme into RiceKit's catalog

Themes in this repository can be installed from inside RiceKit. To add yours,
open a pull request with a folder `themes/<your-theme>/`; the steps are in
[CONTRIBUTING.md](../CONTRIBUTING.md#contributing-a-theme).

Rices can't be submitted here yet. Share the `.rice` file instead: post it
anywhere people can download it.

---

## Writing the files by hand

Everything below is optional. You need a text editor and the `ricekit` command.
To get the command, open **Settings** in RiceKit and choose **Install…** next to
Command for Terminal.

### A theme

A theme is a folder with a `theme.toml` and, if you like, pictures in
`wallpapers/`:

```text
evening-fog/
├── theme.toml
├── ATTRIBUTION.md
└── wallpapers/
    └── 1-fog.jpg
```

```toml
[metadata]
name = "Evening Fog"
author = "Your Name"
version = "1.0.0"
variant = "dark"            # or "light"
description = "Soft greens on slate"

[colors.ansi]               # all 18 are needed
foreground = "#d3c6aa"
background = "#2d353b"
black = "#475258"
red = "#e67e80"
green = "#a7c080"
yellow = "#dbbc7f"
blue = "#7fbbb3"
magenta = "#d699b6"
cyan = "#83c092"
white = "#d3c6aa"
bright_black = "#7a8478"
bright_red = "#e67e80"
bright_green = "#a7c080"
bright_yellow = "#dbbc7f"
bright_blue = "#7fbbb3"
bright_magenta = "#d699b6"
bright_cyan = "#83c092"
bright_white = "#d3c6aa"

[colors.semantic]           # optional; RiceKit works out what you leave out
accent = "#a7c080"
```

The other optional colors are `surface`, `muted`, `border`, `selection`,
`success`, `warning`, `error` and `info`.

To try it, put the folder into `~/.config/ricekit/custom-themes/`. It then shows
up under **Themes**.

### A Rice

The quickest start is to save your desktop as a Rice and change its file. It is
at `~/.config/ricekit/custom-rices/<name>/rice.toml`. After a change, use the
Rice again to see it.

```toml
slug = "evening-fog"        # the same as the folder's name
name = "Evening Fog"
description = "A quiet green desktop with a floating bar"
author = "Your Name"
theme = "everforest"
configs = ["macos-appearance", "terminal-profile"]
screenshots = ["screenshots/desktop.jpg"]   # the first one is the card's picture

[macos]
menu_bar = "auto_hide"

[shell.bar]
height = 32
margin = { x = 12.0, y = 8.0 }
corner_radius = 12.0
background = "alpha(background, 0.85)"
left = [{ widget = "workspaces", style = "pill" }]
center = [{ widget = "clock", format = "%a %H:%M", alt_format = "%d %B" }]
right = [{ widget = "volume" }, { widget = "network" }, { widget = "battery", show_label = true }]

[shell.borders]
width = 2.0
active_color = "green"
inactive = false

[shell.tiling]
inner_gap = 12
outer_gap = 12
layout = "tiles"
```

Leave out `[shell.bar]`, `[shell.borders]` or `[shell.tiling]` and your Rice says
nothing about that part. `wallpaper = "wallpapers/desktop.jpg"` adds a picture of
its own; without it, the theme's wallpaper is used.

**Colors** are best written as names, such as `accent`, `background` or
`bright_blue`, so the Rice also looks right when someone switches themes. You can
change them: `alpha(background, 0.85)`, `darken(surface, 5%)`,
`lighten(blue, 10%)`, `blend(red, blue, 50%)`. A fixed `#rrggbb` works as well.

**The bar** (`[shell.bar]`)

| Setting | What it does |
| --- | --- |
| `position` | `top` or `bottom` |
| `height` | 16 to 64 |
| `margin` | Space around the bar. With `corner_radius` it floats |
| `padding`, `spacing` | Space inside the bar, and between items |
| `background`, `blur` | Color behind the bar; `blur` above 0 makes it frosted |
| `backdrop` | `auto` adds a soft backing only where the wallpaper makes text hard to read. Also `always`, `never` |
| `font` | `{ family = "system", size = 13.0, weight = "medium" }`. `system-mono` or any installed font works |
| `color`, `dim_color`, `accent_color` | Text, quiet text and highlights |
| `left`, `center`, `right` | The items, in order |

Items (`widget = "…"`): `logo`, `workspaces`, `front_app`, `clock`, `battery`,
`volume`, `network`, `cpu`, `memory`, `input_source`, `text`, `spacer`. Each can
have its own `color`, `background`, `icon` (an SF Symbol name) and `show_label`.
`workspaces` has a `style`: `glyph`, `pill` or `dots`.

**Borders** (`[shell.borders]`): `width` (1 to 16), `style` (`round` or
`square`), `active_color`, `inactive_color`, `inactive = false` for only the
window in use, and `transition_ms` for the fade.

**Tiling** (`[shell.tiling]`): `inner_gap`, `outer_gap`, `animation_ms`, and
`layout`: `tiles` (side by side), `accordion` (stacked) or `scrolling` (a long
row that slides). Leave one out and people keep their own setting.

**`configs`** are the colored apps, named as in [`templates/`](../templates). A
Rice can only use templates from this repository or ones the other person
already has. A template of your own has to be
[added here](../CONTRIBUTING.md#contributing-a-template) first.

### Check and pack

```bash
ricekit validate evening-fog            # finds mistakes and says on which line
ricekit rice pack evening-fog           # makes evening-fog.rice
ricekit rice inspect evening-fog.rice   # what others will see before adding it
ricekit theme export <theme>            # a theme you have, as a .ricetheme file
```

A warning that a config "could not be found next to this Rice" is fine outside of
this repository. `ricekit schema rice --json` and `ricekit schema theme --json`
list every setting there is.

## What can't be in a file

A `.rice` or `.ricetheme` file holds only settings, pictures and notes. Scripts
and programs are refused, so opening one can't run anything. The limit is 96 MB
in total and 32 MB for each picture (PNG, JPEG, WebP or HEIC).

A shared Rice still changes how someone's desktop looks, so RiceKit reminds
people to add only Rices from people they trust.
