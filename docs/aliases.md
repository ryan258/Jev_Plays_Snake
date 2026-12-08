# Project Aliases & Short Commands

Short shell commands for running **Jev Plays Snake** from any directory without typing `cd Source` or long flag lists.

Defined in [aliases.zsh](../aliases.zsh). To load them in every new terminal, add a `source` line with your own path to your shell config (e.g. `~/.zshrc`).

To load manually in an already-open shell, from the repo folder:

```zsh
source ./aliases.zsh
```

---

## Quick Reference

| Command | Default behavior | Examples |
|---|---|---|
| `sn [N]` | Run `N` games (default `1`) using `.env` defaults + `--wallpaper` | `sn`, `sn 5`, `sn 3 --wallpaper-style ukiyoe` |
| `snlive [N]` | Run `N` games with `--stream` (live scrolling feed of every call, options, probabilities, latency, forced 0 ms moves, and late/error events) + `--wallpaper` | `snlive`, `snlive 3 --guard sense`, `snlive --guard full` |
| `sns [N]` | Perception-only sensor mode (`--guard sense`) + `--wallpaper` | `sns`, `sns 5` |
| `snr [N]` | Fair raw-board benchmark (`--guard off`) | `snr`, `snr 10`, `snr 100 --seed 42` |
| `snf [N]` | Assisted full-guard run (`--guard full`) + `--wallpaper` | `snf`, `snf 5` |
| `sn40 [N]` | Classic `40×20` raw-board benchmark (`SNAKE_COLS=40 SNAKE_ROWS=20`, needs ≥ 90×33 terminal) | `sn40`, `sn40 10` |
| `sna [N]` | Built-in path-finding algorithm (no API calls) + `--wallpaper` | `sna`, `sna --wallpaper-style sumie` |
| `snplay` | Play Snake manually on the default `16×9` board | `snplay`, `SNAKE_COLS=24 SNAKE_ROWS=12 snplay` |
| `sng [era]` | Build/refresh the lightweight HTML Outputs gallery (`Outputs/index.html`) and open it to browse all runs across all 10 aesthetics, adjust tones, and export 2560×1440 PNG/SVG | `sng`, `sng ukiyoe` |
| `snart [era]` | Re-render the latest `Outputs/*_best.ans` into a multi-era wallpaper and open it in the browser | `snart`, `snart rothko`, `snart Outputs/run_best.ans ukiyoe` |
| `snopen` | Open the newest wallpaper (`*_wallpaper.html`) or best-game screen (`*_best.html`) in the browser | `snopen` |
| `snout` | List the 15 newest files in `Outputs/` | `snout` |
| `snkill` | Kill a leftover `snake` tmux session | `snkill` |
| `sntest` | Run unit + architecture tests (`test_snake_bot`, `test_architecture`) | `sntest`, `sntest -v` |
| `snh` | Print the inline cheat sheet in the terminal | `snh` |

---

## Notes & Tips

- **Extra flags pass straight through.** For any bot command (`sn`, `sns`, `snr`, `snf`, `sn40`, `sna`), any flags after the optional game count are forwarded to `snake_bot.py` (e.g., `sn 3 --model typesafe/jev-1.14 --seed 7`). On slower Wi-Fi, prefix with `SNAKE_DELAY=0.45` (e.g., `SNAKE_DELAY=0.45 snf 1 --stream`).
- **Art eras for `sng` / `snart` / `--wallpaper-style`:** `impressionist` (default), `ukiyoe`, `sumie`, `bauhaus`, `rothko`, `artnouveau`, `pointillism`, `stainedglass`, `watercolor`, `vaporcalm`.
- **Tonal sliders & PNG export:** both the Outputs gallery (`sng`) and individual wallpaper pages (`*_wallpaper.html`) include 5 live tonal sliders (**Brightness**, **Contrast**, **Saturation**, **Warmth**, **Hue**) plus a **Reset** button; clicking **Download PNG (2560×1440)** bakes your active tonal adjustments into the exported image. In the gallery lightbox, use `←`/`→` to step through runs, `1`–`9`/`0` to switch aesthetics, and `Esc` to close.
- **Closing a finished run:** press `Q`, `Esc`, or `Enter` in the bot pane (or `Q` in the game pane) to close both panes cleanly. If a session ever stays around, run `snkill`.
