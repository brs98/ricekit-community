<div align="center">
<img src="https://raw.githubusercontent.com/brs98/ricekit-community/main/assets/ricekit.png" width="100" alt="logo" />
<h2>Ricekit for <a href="https://www.mozilla.org/firefox/" rel="noreferrer noopener" target="_blank">Firefox</a></h2>

<img src="https://raw.githubusercontent.com/brs98/ricekit-community/main/templates/firefox-colors/preview.png" />
</div>

### Usage

> **Experimental.** The extension uses parts of Firefox that only Firefox Developer Edition and Nightly open to add-ons. The usual Firefox refuses it, and it is not on addons.mozilla.org.

1. Register the native messaging host:

   ```bash
   ricekit browser setup
   ```

2. Download `ricekit-firefox.xpi` from the [latest release](https://github.com/brs98/ricekit-community/releases/latest). In Firefox, right-click it and choose "Save Link As…".

3. Load the extension:
   - Open `about:config` and check that `extensions.experiments.enabled` is `true`
   - Open `about:debugging#/runtime/this-firefox`
   - Click "Load Temporary Add-on" and select the file

   > Firefox removes temporary add-ons when it quits. Load the extension again after each restart.
