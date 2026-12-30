<div align="center">
<img src="https://raw.githubusercontent.com/brs98/ricekit-community/main/assets/ricekit.png" width="100" alt="logo" />
<h2>Ricekit for <a href="https://zen-browser.app" rel="noreferrer noopener" target="_blank">Zen Browser</a></h2>
</div>

### Usage

1. Enable custom stylesheets in Zen:
   - Open `about:config` in Zen Browser
   - Search for `toolkit.legacyUserProfileCustomizations.stylesheets`
   - Set it to `true`

2. Link the generated CSS to your Zen profile. Open `about:support` and copy the path next to "Profile Folder", then run this with your path:

   ```bash
   PROFILE="<path of your profile folder>"
   mkdir -p "$PROFILE/chrome"
   ln -s ~/.config/ricekit/active/zen-colors/userChrome.css "$PROFILE/chrome/userChrome.css"
   ```

   If you have a `userChrome.css` already, put this at its top instead: `@import url("file:///Users/<you>/.config/ricekit/active/zen-colors/userChrome.css");`

3. Restart Zen Browser. It reads the file only when it starts, so restart it after each change of theme.
