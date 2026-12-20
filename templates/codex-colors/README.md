<div align="center">
<img src="https://raw.githubusercontent.com/brs98/ricekit-community/main/assets/ricekit.png" width="100" alt="logo" />
<h2>Ricekit for <a href="https://github.com/openai/codex" rel="noreferrer noopener" target="_blank">Codex CLI</a></h2>
</div>

### Usage

Enable this template and apply a RiceKit theme. RiceKit writes `~/.codex/themes/ricekit.tmTheme`, a TextMate theme that the Codex TUI loads for syntax highlighting.

Select it in Codex with `/theme` and choose `ricekit`, or set it in `~/.codex/config.toml`:

```toml
[tui]
theme = "ricekit"
```

Codex reads the theme at startup and does not watch the file. After RiceKit applies a new palette, restart Codex or re-select `ricekit` in `/theme` to see the new colors. If you set `CODEX_HOME`, Codex looks in `$CODEX_HOME/themes/` instead, so move or link the file there.

### What the theme colors

- Code blocks: token foregrounds mapped from the palette (comments, strings, keywords, functions, types, constants).
- Diff line backgrounds: `markup.inserted` / `markup.deleted` (and `diff.*` fallbacks), blended from `background` toward `success` / `error`. Codex only uses these in truecolor and 256-color terminals.
- Inline markdown code, status-line items, and Codex badge scopes (`codex.accent`, `codex.info`, `codex.success`, `codex.warning`, `codex.danger`).

Codex skips token backgrounds, italics, and underlines in code blocks, and draws the `+`/`-` diff signs in fixed terminal green and red.
