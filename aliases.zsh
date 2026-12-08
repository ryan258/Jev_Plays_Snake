# Project aliases and short commands for Jev Plays Snake.
# Load for the current shell (from the repo folder):
#   source ./aliases.zsh
# Or add that line to ~/.zshrc (or $ZDOTDIR/aliases.zsh) to load automatically.

if [[ -n "${ZSH_VERSION:-}" ]]; then
  export SNAKE_REPO="${0:A:h}"
else
  export SNAKE_REPO="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
fi

_snake_bot() {
  (cd "$SNAKE_REPO/Source" && python3 snake_bot.py "$@")
}

# ---- Play & Bot Runs -------------------------------------------------------

# Play manually on the default 16x9 board (pass SNAKE_COLS/SNAKE_ROWS to resize).
snplay() {
  (cd "$SNAKE_REPO/Source" && python3 snake.py "$@")
}

# Quick demo: 1 game (or pass N: `sn 5`) with prize wallpaper enabled.
sn() {
  local n=1
  if [[ $# -gt 0 && "$1" =~ ^[0-9]+$ ]]; then n="$1"; shift; fi
  _snake_bot --games "$n" --wallpaper "$@"
}

# Live streaming feed of every call & AI response: `snlive` or `snlive 3 --guard full`.
snlive() {
  local n=1
  if [[ $# -gt 0 && "$1" =~ ^[0-9]+$ ]]; then n="$1"; shift; fi
  _snake_bot --games "$n" --stream --wallpaper "$@"
}

# 5x5 demo/presentation grid mode: `sndemo` or `sndemo 3 --player algorithm`.
sndemo() {
  local n=1
  if [[ $# -gt 0 && "$1" =~ ^[0-9]+$ ]]; then n="$1"; shift; fi
  _snake_bot --demo --games "$n" --stream --wallpaper "$@"
}

# Perception-only sensor mode: `sns` (1 game) or `sns 5` (5 games) + wallpaper.
sns() {
  local n=1
  if [[ $# -gt 0 && "$1" =~ ^[0-9]+$ ]]; then n="$1"; shift; fi
  _snake_bot --guard sense --games "$n" --wallpaper "$@"
}

# Fair raw-board benchmark: `snr` (1 game) or `snr 10` (10 games).
snr() {
  local n=1
  if [[ $# -gt 0 && "$1" =~ ^[0-9]+$ ]]; then n="$1"; shift; fi
  _snake_bot --guard off --games "$n" "$@"
}

# Assisted full-guard run: `snf` (1 game) or `snf 5` (5 games) + wallpaper.
snf() {
  local n=1
  if [[ $# -gt 0 && "$1" =~ ^[0-9]+$ ]]; then n="$1"; shift; fi
  _snake_bot --guard full --games "$n" --wallpaper "$@"
}

# Classic 40x20 raw-board benchmark (needs >= 90x33 terminal): `sn40` or `sn40 10`.
sn40() {
  local n=1
  if [[ $# -gt 0 && "$1" =~ ^[0-9]+$ ]]; then n="$1"; shift; fi
  (cd "$SNAKE_REPO/Source" && SNAKE_COLS=40 SNAKE_ROWS=20 python3 snake_bot.py --guard off --games "$n" "$@")
}

# Built-in path-finding algorithm (no API calls): `sna` (1 game) + wallpaper.
sna() {
  local n=1
  if [[ $# -gt 0 && "$1" =~ ^[0-9]+$ ]]; then n="$1"; shift; fi
  _snake_bot --player algorithm --games "$n" --wallpaper "$@"
}

# ---- Wallpapers & Outputs --------------------------------------------------

# Re-render the latest *_best.ans into a multi-era wallpaper and open it.
# Usage: `snart` | `snart ukiyoe` | `snart path/to/file_best.ans rothko`
snart() {
  [[ -n "${ZSH_VERSION:-}" ]] && setopt local_options null_glob
  local target="" style="impressionist"
  if [[ -n "${1:-}" && -f "${1:-}" ]]; then
    target="$1"
    style="${2:-impressionist}"
  else
    [[ -n "${1:-}" ]] && style="$1"
    target="$(ls -t "$SNAKE_REPO"/Outputs/*_best.ans 2>/dev/null | head -n 1)"
  fi
  if [[ -z "$target" ]]; then
    echo "No *_best.ans files found in $SNAKE_REPO/Outputs" >&2
    return 1
  fi
  _snake_bot --rerender "$target" --wallpaper-style "$style" || return $?
  local stem="${target%.ans}"
  stem="${stem%_best}"
  local html="${stem}_wallpaper.html"
  [[ -f "$html" ]] && open "$html"
}

# Build (or refresh) the lightweight HTML Outputs gallery and open it in the browser.
# Usage: `sng` | `sng ukiyoe`
sng() {
  local style="${1:-impressionist}"
  _snake_bot --gallery --wallpaper-style "$style" || return $?
  open "$SNAKE_REPO/Outputs/index.html"
}

# Serve the Outputs gallery on localhost with one-click delete & disk-synced stars.
# Usage: `snserve` | `snserve kintsugi`
snserve() {
  local style="${1:-impressionist}"
  _snake_bot --serve --wallpaper-style "$style"
}

# Open the newest wallpaper (or newest best-game screen) in the browser.
snopen() {
  [[ -n "${ZSH_VERSION:-}" ]] && setopt local_options null_glob
  local latest
  latest="$(ls -t "$SNAKE_REPO"/Outputs/*_wallpaper.html "$SNAKE_REPO"/Outputs/*_best.html 2>/dev/null | head -n 1)"
  if [[ -z "$latest" ]]; then
    echo "No wallpaper or best-screen HTML found in $SNAKE_REPO/Outputs" >&2
    return 1
  fi
  open "$latest"
}

# List recent output files.
snout() {
  ls -lt "$SNAKE_REPO/Outputs" | head -n 15
}

# ---- Utilities -------------------------------------------------------------

# Kill a leftover 'snake' tmux session.
snkill() {
  tmux kill-session -t snake 2>/dev/null && echo "Killed tmux session 'snake'." || echo "No 'snake' tmux session running."
}

# Run unit + architecture tests.
sntest() {
  (cd "$SNAKE_REPO/Source" && python3 -m unittest test_snake_bot test_architecture "$@")
}

# Print this short cheat sheet.
snh() {
  cat <<'EOF'
Jev Plays Snake — quick commands:
  sn [N]        Run bot N games (default 1) + wallpaper
  snlive [N]    Run bot with live streaming call/response feed
  sndemo [N]    5x5 demo/presentation grid mode + live stream
  sns [N]       Sensor-only mode (--guard sense) + wallpaper
  snr [N]       Raw-board benchmark (--guard off)
  snf [N]       Full-guard assisted mode + wallpaper
  sn40 [N]      Classic 40x20 raw-board benchmark
  sna [N]       Built-in algorithm player (no API) + wallpaper
  snplay        Play Snake manually
  sng [era]     Build & open HTML gallery browser for Outputs/
  snserve [era] Serve Outputs gallery locally (one-click delete & stars)
  snart [era]   Re-render latest *_best.ans wallpaper & open it
  snopen        Open latest wallpaper / best screen in browser
  snout         List recent files in Outputs/
  snkill        Kill leftover 'snake' tmux session
  sntest        Run unit + architecture tests
  snh           Show this help
EOF
}
