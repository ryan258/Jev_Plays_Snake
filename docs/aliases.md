# Project Aliases & Short Commands

Short shell commands for running **Jev Plays Snake** from any directory without typing `cd Source` or long flag lists.

Defined in [aliases.zsh](../aliases.zsh) and auto-loaded from `$ZDOTDIR/aliases.zsh` (`~/dotfiles/zsh/aliases.zsh`).

To load manually in an already-open shell:

```zsh
source /Users/ryanjohnson/Projects/Jev_Plays_Snake/aliases.zsh
```

---

## Quick Reference

| Command | Default behavior | Examples |
|---|---|---|
| `sn [N]` | Run `N` games (default `1`) using `.env` defaults + `--wallpaper` | `sn`, `sn 5`, `sn 3 --wallpaper-style ukiyoe` |
| `sns [N]` | Perception-only sensor mode (`--guard sense`) + `--wallpaper` | `sns`, `sns 5` |
| `snr [N]` | Fair raw-board benchmark (`--guard off`) | `snr`, `snr 10`, `snr 100 --seed 42` |
| `snf [N]` | Assisted full-guard run (`--guard full`) + `--wallpaper` | `snf`, `snf 5` |
| `sn40 [N]` | Classic `40×20` raw-board benchmark (`SNAKE_COLS=40 SNAKE_ROWS=20`, needs ≥ 90×33 terminal) | `sn40`, `sn40 10` |
| `sna [N]` | Built-in path-finding algorithm (no API calls) + `--wallpaper` | `sna`, `sna --wallpaper-style sumie` |
| `snplay` | Play Snake manually on the default `16×9` board | `snplay`, `SNAKE_COLS=24 SNAKE_ROWS=12 snplay` |
| `snart [era]` | Re-render the latest `Outputs/*_best.ans` into a multi-era wallpaper and open it in the browser | `snart`, `snart rothko`, `snart Outputs/run_best.ans ukiyoe` |
| `snopen` | Open the newest wallpaper (`*_wallpaper.html`) or best-game screen (`*_best.html`) in the browser | `snopen` |
| `snout` | List the 15 newest files in `Outputs/` | `snout` |
| `snkill` | Kill a leftover `snake` tmux session | `snkill` |
| `sntest` | Run unit + architecture tests (`test_snake_bot`, `test_architecture`) | `sntest`, `sntest -v` |
| `snh` | Print the inline cheat sheet in the terminal | `snh` |

---

## Notes & Tips

- **Extra flags pass straight through.** For any bot command (`sn`, `sns`, `snr`, `snf`, `sn40`, `sna`), any flags after the optional game count are forwarded to `snake_bot.py` (e.g., `sn 3 --model typesafe/jev-1.14 --seed 7`).
- **Art eras for `snart` / `--wallpaper-style`:** `impressionist` (default), `ukiyoe`, `sumie`, `bauhaus`, `rothko`, `artnouveau`, `pointillism`, `stainedglass`, `watercolor`, `vaporcalm`. The opened `*_wallpaper.html` also includes a live switcher for all 10 eras and a 1-click 2560×1440 PNG download button.
- **Closing a finished run:** press `Q`, `Esc`, or `Enter` in the bot pane (or `Q` in the game pane) to close both panes cleanly. If a session ever stays around, run `snkill`.
