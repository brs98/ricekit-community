# RiceKit community

Themes, colors for your apps, and whole desktops for [RiceKit](https://ricekit.app), which changes how your whole Mac looks. Everything here is open, and you can add to it.

![A desktop in the Osaka Jade theme: a bar at the top and three windows side by side, all in greens](./rices/osaka-jade-desktop/screenshots/desktop-2.jpg)

*The Rice [Osaka Jade](./rices/osaka-jade-desktop), one of the desktops in this repository.*

## Get RiceKit

RiceKit needs macOS 14 or newer. Download it at [ricekit.app](https://ricekit.app), or use [Homebrew](https://brew.sh):

```bash
brew install --cask brs98/tap/ricekit
```

Themes, wallpapers and app colors are free. Tiling, the bar, window borders, RiceKit's Dock, Rices, the schedule and integrations work for 14 days, then need a license: $29 once.

You don't need to download anything from this page. RiceKit shows the themes and Rices from here in its window, under More Themes and More Rices. In Terminal, `ricekit marketplace list` shows the templates and integrations too, and `ricekit marketplace install <name>` gets one.

## Make your own

[Make and share your own](./docs/creating.md) shows how to make a theme or a whole desktop (a Rice) and share it as one file. No code needed.

## What is here

| Folder | What it is | Pull requests |
| --- | --- | --- |
| [`themes/`](./themes) | Colors and wallpapers | Welcome |
| [`templates/`](./templates) | Colors for one app each: terminals, editors and more | Welcome |
| [`integrations/`](./integrations) | Send the colors of a theme to smart lights and other services. So far there is one, for Govee; the [guide](./integrations/README.md) shows how to set it up | Welcome |
| [`rices/`](./rices) | Rices: whole desktops with a theme, a bar, window borders and tiling | Not yet. [Share yours as a file](./docs/creating.md#share-your-desktop-as-a-rice) |
| [`userstyles/`](./userstyles) | Colors for websites, made from the styles of Catppuccin. Experimental | Welcome |
| [`extensions/`](./extensions) | Browser extensions that pass a theme on to the browser. Experimental, and in no extension store | Welcome |

[CONTRIBUTING.md](./CONTRIBUTING.md) has the steps for each. RiceKit itself is a commercial app and its source code is not public.

## Help

- A theme, template or integration from here doesn't work: [open an issue](https://github.com/brs98/ricekit-community/issues)
- RiceKit itself doesn't work: [report it here](https://github.com/brs98/ricekit-releases/issues/new/choose)
- Your license: [support@ricekit.app](mailto:support@ricekit.app)

## How it reaches RiceKit

Each release of this repository (`content-v*`) holds `ricekit-content-v{N}.tar.gz`, its checksum and a `manifest.json` with the list of what is in it. RiceKit checks the checksum before it uses a release. Getting a Rice also gets the theme and templates it uses. It installs no apps or integrations, and your desktop stays as it is until you use the Rice.

## License

See the `LICENSE` files in the folders, and `ATTRIBUTION.md` for the wallpapers and pictures. What you contribute is under the license of the folder it is in.
