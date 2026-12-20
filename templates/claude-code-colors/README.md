<div align="center">
<img src="https://raw.githubusercontent.com/brs98/ricekit-community/main/assets/ricekit.png" width="100" alt="logo" />
<h2>Ricekit for <a href="https://code.claude.com/docs/en/terminal-config" rel="noreferrer noopener" target="_blank">Claude Code</a></h2>
</div>

### Usage

Enable this template and apply a RiceKit theme. RiceKit writes `~/.claude/themes/ricekit.json`, a [Claude Code custom theme](https://code.claude.com/docs/en/terminal-config#create-a-custom-theme) that overrides every documented color token from the active palette.

Select it once in Claude Code: run `/theme` (or open the theme picker in `/config`) and choose **RiceKit**. Claude Code stores `custom:ricekit` as your theme preference. RiceKit does not edit `~/.claude/settings.json`.

Claude Code watches `~/.claude/themes/` and reloads the theme when RiceKit applies a new palette, so no restart is needed. If RiceKit does not appear in `/theme` the first time, restart Claude Code once.

### Notes

- The theme always uses Claude Code's `dark` preset as its `base`, because config templates cannot read the RiceKit theme variant. Every documented token is overridden from the palette, so light RiceKit themes still get palette colors.
- Diff, selection, and message background tokens are blended from `background` toward a palette color, so they stay readable on both dark and light themes.
