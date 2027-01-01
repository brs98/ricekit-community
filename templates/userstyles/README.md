<div align="center">
<img src="https://raw.githubusercontent.com/brs98/ricekit-community/main/assets/ricekit.png" width="100" alt="logo" />
<h2>Ricekit for <a href="https://github.com/openstyles/stylus" rel="noreferrer noopener" target="_blank">Userstyles</a></h2>
</div>

### Usage

The template gives your browser the colors of your theme. The styles for websites that use them are a separate download, so you need both: the colors (option A or B), then the styles.

This config renders `~/.config/ricekit/active/userstyles/rk-vars.css` containing the 22 ricekit ANSI+semantic tokens and 13 OKLCH-derived Catppuccin slots as CSS custom properties.

#### Colors, option A — live reload via Ricekit Firefox addon

Experimental: the addon works only in Firefox Developer Edition and Nightly. In any other browser, use option B.

1. Run the native-messaging host setup:

   ```bash
   ricekit browser setup
   ```

2. Download `ricekit-firefox.xpi` from the [latest release](https://github.com/brs98/ricekit-community/releases/latest) and load it: `about:debugging#/runtime/this-firefox` → Load Temporary Add-on. Firefox removes it when it quits, so load it again after each restart.

#### Colors, option B — static fallback (no addon)

In Firefox, put this at the top of `chrome/userContent.css` in your profile folder, and set `toolkit.legacyUserProfileCustomizations.stylesheets` to `true` in `about:config`:

```css
@import url("file:///Users/<you>/.config/ricekit/active/userstyles/rk-vars.css");
```

Firefox reads the file only when it starts, so restart it after each change of theme.

In any other browser, or if you prefer, paste the contents of `rk-vars.css` into a new Stylus style that applies to every website. That is a copy: paste it again after each change of theme.

#### The styles, for both options

1. Install [Stylus](https://github.com/openstyles/stylus) in your browser.

2. Download [`userstyles/build/import.json`](../../userstyles/build/import.json) and import it in Stylus → Manage → Import. Without this step no website changes. Stylus auto-updates each style via `@updateURL` on its 24h poll.

### Userstyles ecosystem

The bulk of supported sites comes from upstream [Catppuccin Userstyles](https://github.com/catppuccin/userstyles). The build tooling under [`userstyles/`](../../userstyles/) redirects each style to Ricekit's Catppuccin standard-library adapter and converts dynamic LESS color math (`fade`, `lighten`) into CSS relative-color syntax. Accepted styles remain `.user.less` files with `@preprocessor less`; unsupported styles are excluded with a build warning. The accepted styles are included in the Stylus-importable `build/import.json`. The `rk-vars.css` rendered by this template provides the `--rk-*` values they read at runtime, including SVG alpha-mask filters whose colors are rendered from the active theme's RGB channels without JavaScript.

Sites Catppuccin doesn't cover are welcome as **ricekit-native userstyles**. These are not transformed and are written directly against `--rk-*` variables. The build loop bundles them into the same `import.json` alongside the transformed Catppuccin styles. See [`userstyles/README.md`](../../userstyles/README.md) for the full pipeline.
