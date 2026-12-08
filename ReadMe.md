# Jev Plays Snake
Docs 11-08-26 V1 (For questions or comments:  Stephen Witty switty@level500.com)  
V2 updates 12-07-26 by Ryan Johnson ([ryanleej.com](https://ryanleej.com)): OpenRouter support, the `--guard` modes, the sensor view, art-era wallpapers, and short commands  

### Project Overview:
This project tests how well TypeSafe's Jev decision model can play the classic game of Snake in real time. The project has two parts: a terminal Snake game, and a bot that plays the game from the outside. The bot never touches the game's code or memory. It only does what a person could do: it reads the screen through tmux and presses the arrow keys. On every move the bot turns the screen into a plain text grid and sends it to Jev, along with the rules and the three legal moves (never the reversal). By default Jev sees only the raw board, with no hints from the code, and picks a move (the optional `--guard` modes add hints and are "assisted" runs; see Command Line Options). The snake moves every 0.3 seconds, so any answer that arrives too late is dropped and the snake keeps going straight. Every move is logged (the board, Jev's answer, its confidence and response time, and the cost), and the screen of the best game is saved at the end of each run. A built-in path-finding player is also included, for comparison with a non-AI player. The software was written by Claude Code.

<img src="Pics/Best Game.png" width="500">

### V2 Results (12-07-26, same Jev model):
- **Best score 126**, filling 90.3% of the 16 × 9 board in one 4,967-move game (about 25 minutes, total cost $0.06)
- This used `--guard full`, an ASSISTED mode: the code blocks unsafe moves, and 57% of moves were forced moves made by the code, not Jev
- With `--guard sense` (better board view only, no move filtering), Jev averaged 16.8 over 6 games, best 23
- Full breakdown: [How Jev went from score 6 to 126](docs/why-jev-is-now-a-master-snake-player-compared-to-before.md)

### V1 Results (100 game run, raw board, no help):
- Average score 9.3, best 27 (score = food eaten)
- Median Jev response time 125 ms, 99% of answers under 266 ms
- 1.3% of answers arrived too late to use
- 1 API error (a timeout) in 20,518 calls
- Total cost $1.10 for 100 games
- Jev's main weakness: it chases the food into its own body
- For comparison, the built-in path-finding player reached a score of 689 after more than 6 hours and was still going when stopped

### Reports / Documentation:
- [Happy Path Setup Guide](HAPPY-PATH.md) (5-minute walkthrough to install, run Jev live, and browse/export wallpapers)
- [A story of 2 100-game Python runs](docs/a-story-of-2-100-game-python-runs.md) (comparing the 2026-11-07 TypeSafe direct run with the 2026-11-17 OpenRouter rerun)
- [How Jev went from score 6 to 126 on the same model](docs/why-jev-is-now-a-master-snake-player-compared-to-before.md) (comparing raw-board, perception-only `sense`, and full-guard runs up to score 126 / 90.3% board fill)
- [Project Aliases & Short Commands](docs/aliases.md) (quick reference for `sn`, `sns`, `snr`, `snart`, `sntest`, etc.)
- A presentation that covers the project can be found below:
- [Presentation Link (V1 — 11/12/26)](Presentations/Jev_Plays_Snake_V1_111226.pdf)
- [Presentation Update (V2 — 12/07/26: "What Is the Secret?")](Presentations/Jev_Plays_Snake_V2_120726.html)
- Example run recorded:
- [Video](https://www.youtube.com/watch?v=d_FNSkt7MnM)

### Usage:
- The software is written in Python and runs in a terminal (originally tested on Ubuntu with Python 3.14 and tmux 3.6; also runs on macOS)
- Python 3 is required. It comes with Ubuntu; if it is missing: sudo apt install python3
- No extra Python packages are needed, only Python's standard library
- tmux is required: sudo apt install tmux
- Provide an API key via `.env` (copy `.env.example` to `.env` and set `OPENROUTER_API_KEY` or `TYPESAFE_API_KEY`), environment variables, or `jev_key.txt` in the directory the bot is started from
- The default board is 16 × 9 (16:9 widescreen, requiring at least a 50 × 22 terminal). Pass `--demo` for a fast 5 × 5 presentation grid (minimum 40 × 16 terminal), `--grid WxH` for any custom size ≥ 5 × 5, or set `SNAKE_COLS` and `SNAKE_ROWS` (for example, `SNAKE_COLS=40 SNAKE_ROWS=20` for the original 40 × 20 benchmark board, which needs at least a 90 × 33 terminal)
- Run the commands below from the `Source/` directory that holds `snake.py` and `snake_bot.py`
- Play the game yourself: `python3 snake.py` (arrow keys steer, P pauses, Q quits)
- Watch Jev play one game: `python3 snake_bot.py --games 1`
- Watch the built-in path-finding player instead (no API calls): `python3 snake_bot.py --player algorithm --games 1` (one game can run for hours)
- Press Q in the game to stop early; once a run finishes, press Q, Esc, or Enter in the bot pane (or Q in the game) to close both panes
- Each run writes a log (.jsonl, plus a readable .txt) and the best game's screen (.html and .ans — including a snapshot if stopped mid-game) to the `Outputs/` directory (configurable with `--log-dir`), automatically updates `Outputs/index.html`, and writes optional art-era wallpapers (`_wallpaper.svg` and `_wallpaper.html`) when `--wallpaper` is enabled
- The bot stops with a message if the TypeSafe or OpenRouter account runs out of credits, the API key is rejected, or 10 calls in a row fail

### Shortcuts / Project Aliases:
To avoid typing long commands (or `cd Source`), load [aliases.zsh](aliases.zsh):
```zsh
source ./aliases.zsh   # run from the repo folder
```
Run `snh` anytime to print the short command list, or see [docs/aliases.md](docs/aliases.md) for the full reference (`sn`, `snlive`, `sndemo`, `sns`, `snr`, `snf`, `sn40`, `sna`, `snplay`, `sng`, `snserve`, `snart`, `snopen`, `snout`, `snkill`, `sntest`). To load them in every new terminal, add `source /path/to/Jev_Plays_Snake/aliases.zsh` (with your own path) to your shell config (e.g. `$ZDOTDIR/aliases.zsh` or `~/.zshrc`).

### Command Line Options:
snake.py (the game) accepts `--demo` (5×5 presentation grid) and `--grid WxH` (custom board size ≥ 5×5). Keys while playing:
- Arrow keys: steer
- P or Space: pause / resume
- R, Space, or Enter: play again after a game ends
- Q or Esc: quit

- snake_bot.py (the bot) opens a tmux session with the game on top and the bot's stats below, then plays:
- --player jev | openrouter | algorithm: who picks the moves (default from `SNAKE_PLAYER` in `.env`, or `openrouter` if `OPENROUTER_API_KEY` is set, else `jev`)
- --env-file FILE: load environment variables from FILE (default searches `./.env`, `Source/.env`, `../.env`)
- --guard off | sense | prompt | safe | full: how much help the AI gets. Default `off` = raw board, the benchmark (the results above are raw-board). The other modes are ASSISTED runs and are not comparable with raw-board scores (logs are marked "ASSISTED"): `sense` replaces the space-padded dot-grid with a compact sensor view (full unclipped grid on boards ≤ 200 cells such as 16×9, or a 7×7 local crop on larger boards, plus wall distances, relative food/tail offsets, and immediate neighbor facts) with zero pathfinder hints or move filtering; `prompt` adds lookahead reachability notes without filtering; `safe` filters 1-step wall/body collisions; `full` also filters dead-end pockets. `safe` and `full` also short-circuit forced 1-option turns in 0 ms and fall back to the path-finder on must-turn frames
- --seed N: seed the random tie-breaks so a run can be repeated (the API's answers still vary)
- --compact-grid / --no-compact-grid: send compact unpadded grid + coordinate header to cut token count ~45% (default on for `prompt`/`safe`/`full`; `--guard off` always sends the classic board and `--guard sense` always sends the sensor view)
- --cot / --no-cot: on OpenRouter chat models, include a brief `"plan"` lookahead field before `"move"` in the JSON response (default on via `OPENROUTER_COT=1`)
- --games N: number of games to play, then stop (default 0 = keep playing until Q is pressed in the game)
- --demo: 5×5 demo/presentation grid mode (shortcut for `--grid 5x5`)
- --grid WxH: custom board size as `WxH` (minimum `5x5`, default `16x9`, classic `40x20`)
- --key-file FILE: file holding the API key (default jev_key.txt in the directory the bot is started from)
- --model NAME: AI model to request (default `OPENROUTER_MODEL` or `JEV_MODEL` from `.env`, e.g. `google/gemini-2.5-flash-lite` or `jev-latest`)
- --log FILE: log file to append to (default a new file in `--log-dir` named for the player, date, and time, for example `jev_20261107_190304.jsonl`)
- --log-dir DIR: directory for logs and best game screens (default `Outputs/` at the repo root)
- --no-log: don't keep a log (the best game screen is still saved)
- --wallpaper: save the best finalized board as a full-bleed 16:9 (2560×1440) art-era monitor wallpaper (`_wallpaper.svg` + `_wallpaper.html` with live era switcher, 5 tonal sliders, and 1-click PNG export with tonal adjustments baked in)
- --wallpaper-style STYLE: choose the default art era for wallpaper export (default `impressionist`; 20 styles: `impressionist`, `ukiyoe`, `sumie`, `bauhaus`, `rothko`, `artnouveau`, `pointillism`, `stainedglass`, `watercolor`, `vaporcalm`, `karesansui`, `kintsugi`, `shibori`, `celadon`, `bamboo`, `koipond`, `shoji`, `terrazzo`, `aurora`, `wabisabi`)
- --rerender FILE: re-render any saved `*_best.ans` board into a multi-era wallpaper without running a game or API call
- --gallery: build a lightweight HTML Outputs browser (`index.html` + cached `_gallery/*.svg` / `.svg.js`) in `--log-dir` to browse all runs across all 20 aesthetics with full keyboard navigation (`?` for shortcuts), starring & Favorites filter, live tonal sliders, lightbox preview, delete/cleanup workflows, and 1-click 2560×1440 PNG + SVG export (runs also auto-refresh `Outputs/index.html` when they finish; use `sng` to open)
- --serve [--port PORT]: build and serve the Outputs gallery on `127.0.0.1` so starring syncs to disk (`_gallery/stars.json`) and Delete / Clean up unstarred remove files directly from the browser (use `snserve`)
- --delete STEM [STEM ...]: delete all saved logs, screens, wallpapers, and gallery cache files for the given run stem(s) in `--log-dir`, then rebuild `index.html` and exit
- --stream: print a live scrolling feed of every call and AI response (options sent, chosen move, confidence/probabilities, latency, token count, forced 0 ms moves, late/error events) in the bot pane as moves happen (use `snlive` for 1-word launch)
- --target PANE: play a game already running in tmux pane PANE instead of opening a new session
- --version: show the bot's version and exit
- -h, --help: show the options and exit
- Environment variables (or `.env`): `OPENROUTER_API_KEY`, `OPENROUTER_MODEL`, `OPENROUTER_BASE_URL`, `OPENROUTER_COT`, `TYPESAFE_API_KEY`, `JEV_MODEL`, `SNAKE_PLAYER`, `SNAKE_GUARD`, `SNAKE_COMPACT_GRID`, `SNAKE_COLS`, `SNAKE_ROWS`, `SNAKE_DELAY`

### Code layout:
The bot is one program built from small modules in `Source/snakebot/`, stacked in layers. A module may only use modules in lower layers (a test checks this). Start it with `python3 snake_bot.py` from the Source directory.

| Layer | Modules | Job |
|---|---|---|
| 0 | config, geometry, prompts, tmuxio | settings, directions, the AI's rules text, talking to tmux |
| 1 | env, screen, pathfinding | .env and API key, reading the screen, path-finding |
| 2 | guard, players/wire, players/models | which moves the AI sees, message formats, model names |
| 3 | players/base, jev, openrouter, algorithm | the players |
| 4-5 | players (factory), report, runlog | picks the player, best-game picture & art-era wallpapers, the log |
| 6-8 | runner, launcher, cli | the main loop, opening tmux, the command line |

To add a feature, put it in the lowest layer that makes sense. If the layer test fails, you reached up: move the shared piece down.

### Tests:
- No network, tmux, or API key needed. From the Source directory:
  - python3 -m unittest -v test_snake_bot (screen reading, sensor view, tracker, path-finder, guard, .env loader, reply parsing, player errors, wallpaper export)
  - python3 -m unittest -v test_architecture (the layer rule)

### Credit:
- This project was influenced by an earlier project: [typesafe-snake by sorrycc](https://github.com/sorrycc/typesafe-snake)
- No code was copied from it
