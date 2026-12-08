# Happy Path — Running Jev Plays Snake on Your Computer

Go from a fresh clone to watching Jev play Snake live, streaming its move-by-move decisions, and exporting 2560×1440 art wallpapers in under 5 minutes.

---

## 0. What You Need

Only **Python 3** (standard library only — **no `pip install`**) and **`tmux`**:

- **macOS:**
  ```zsh
  brew install tmux
  ```
- **Ubuntu / Debian:**
  ```bash
  sudo apt update && sudo apt install -y python3 tmux
  ```

> **Terminal size:** The default `16×9` widescreen board needs at least **50 columns × 22 rows** (`--demo` 5×5 presentation mode needs only **40 × 16**; classic `40×20` needs **90 × 33**).

---

## 1. Clone & Verify (No API Key Needed)

```bash
git clone <repo-url> Jev_Plays_Snake
cd Jev_Plays_Snake
```

Load the project's short commands (works in `zsh` and `bash`, from any directory):

```bash
source ./aliases.zsh
```

Run the self-test (no network, tmux, or API key required):

```bash
sntest
```

Try a quick local test with **no API calls**:

- **Play Snake yourself:** `snplay` (arrow keys steer, `P` pauses, `Q` quits)
- **Watch the built-in path-finder play 1 game:** `sna` (press `Q` anytime to stop early)

---

## 2. Add Your API Key

Copy the template and add **either** an OpenRouter key (easiest) **or** a direct TypeSafe key:

```bash
cp .env.example .env
```

Open `.env` in any editor and set:

```dotenv
# Option A — OpenRouter (recommended)
SNAKE_PLAYER=openrouter
OPENROUTER_API_KEY=sk-or-...
OPENROUTER_MODEL=typesafe/jev-1.13

# Option B — Direct TypeSafe API (leave Option A blank)
# SNAKE_PLAYER=jev
# TYPESAFE_API_KEY=...
# JEV_MODEL=jev-latest
```

> `.env` is gitignored so your key stays local.

---

## 3. Watch Jev Play Live

Start with **1 game + live call/response stream + wallpaper export**:

```bash
snlive
```

This opens a split `tmux` window:
- **Top pane:** the live Snake game (0.3 s per move).
- **Bottom pane:** a live play-by-play feed showing every move's options, Jev's choice, confidence/probabilities, latency in ms, and `[FORCED 0ms]` corridors.

When the game finishes, press **`Q`**, **`Esc`**, or **`Enter`** in the bot pane (or **`Q`** in the game) to close both panes cleanly.

### Compare the 3 Modes

| Command | Mode | What it tests |
|---|---|---|
| `snr 3` | `--guard off` | **Fair raw-board benchmark** (space-padded ASCII grid, zero help) |
| `sns 3` | `--guard sense` | **Perception-only** (tokenizer-friendly coordinates + local sensors; zero filtering, zero pathfinder) |
| `snf 1` | `--guard full` | **Full hybrid guard** (1-step safety + tail-reachability dead-end filter + 0 ms forced corridors) |
| `sn40 1` | `40×20` raw | Original V1 `40×20` benchmark board (`SNAKE_COLS=40 SNAKE_ROWS=20`) |
| `sndemo 1` | `5×5` demo | Fast `5×5` presentation/demo grid (`--demo`, works in compact windows) |

Add `--stream` to any of them (e.g., `sns 3 --stream` or `snf 1 --stream`) to watch the live call/response ticker.

---

## 4. Browse Outputs, Tune Tones & Export 2560×1440 Wallpapers

Every run saves logs (`.jsonl` + readable `.txt`), the best game's final screen (`_best.html` + `_best.ans` — including a snapshot if stopped mid-game), and automatically updates `Outputs/index.html`.

Open the lightweight HTML Outputs browser (or run `snserve` for one-click in-browser delete):

```bash
sng       # static Outputs/index.html
snserve   # local server with direct one-click delete & disk-synced stars
```

Inside `Outputs/index.html` you can:
- Flip **every saved run** across **20 aesthetics** (the 10 original art eras plus 10 Zen styles: *Zen Garden, Kintsugi, Indigo Shibori, Song Celadon, Bamboo Mist, Koi Pond, Shoji Dawn, Terrazzo, Nordic Mist, Moss Temple*).
- Navigate **100% by keyboard** — press **`?`** (or click the `?` button) anytime to view all shortcuts (`←↓↑→`/`hjkl` move, `[`/`]` cycle aesthetics, `s` star, `f` favorites, `d` delete, `p`/`v` download PNG/SVG, `/` search, `Enter` preview).
- **Star favorites** and filter down to starred runs, or **Delete / Clean up unstarred** old runs (instant via `snserve`, or one-click copyable CLI command in static `file://` mode).
- Dial in **5 live tonal sliders** (*Brightness, Contrast, Saturation, Warmth, Hue*) + **Reset** (`r`), baked straight into the 2560×1440 PNG export.

Want to re-render just your latest run into a standalone wallpaper page?

```bash
snart ukiyoe
```

---

## 5. Make the Short Commands Permanent (Optional)

Add this line to `~/.zshrc` (or `~/.bashrc`):

```zsh
[[ -f "/path/to/Jev_Plays_Snake/aliases.zsh" ]] && source "/path/to/Jev_Plays_Snake/aliases.zsh"
```

Type **`snh`** anytime in any terminal for the full cheat sheet (see also [docs/aliases.md](docs/aliases.md)).

---

## Quick Troubleshooting

| Symptom | Fix |
|---|---|
| `Terminal too small: need at least 50 columns x 22 rows` | Widen/maximize your terminal window (or ≥ 90×33 for `sn40`). |
| `A 'snake' tmux session already exists` | Run `snkill` (or `tmux kill-session -t snake`). |
| Bot stops with a credit/key error | Check `OPENROUTER_API_KEY` or `TYPESAFE_API_KEY` in `.env` and account balance. |
| Late answers / wall crashes on slow Wi-Fi | Raise the step delay: `SNAKE_DELAY=0.45 snf 1 --stream` (default is `0.3` s). |
| Want to run without aliases | From `Source/`: `python3 snake_bot.py --games 1 --stream --wallpaper` (see `python3 snake_bot.py --help`). |
