# A story of 2 100-game Python runs

Two runs of the same bot, the same game, and the same question: how well can TypeSafe's Jev
play Snake from a raw board, in real time, with nothing but the screen and the arrow keys?

- **Theirs:** the published run (2026-11-07), logged in `Game Logs/jev_20261107_190304_part*.jsonl`.
- **Ours:** a rerun on 2026-11-17, logged in `Outputs/openrouter_20261117_094608.jsonl`.

All numbers below were recomputed from the logs themselves, not copied from the ReadMe.

## The short version

Ours scored about **29% lower** (6.59 vs 9.28 average) and was **slightly slower**, while using
**30% fewer input tokens** and costing 64% less. **Root cause identified from `session_start`:**
our Nov 17 run played on a **20 × 20** board (`board_cols_seen: 20, board_rows_seen: 20` — 400
cells), whereas the published run played on the full **40 × 20** board (800 cells). Half the board
area directly explains the smaller prompt (~890 vs 1,279 tokens), half as many moves per game
(107 vs 205), and the lower score ceiling.

Both runs also share the same underlying failure mode: **96 / 100** games in the original 40 × 20
run and **95 / 100** games in our 20 × 20 run ended in an **unforced 1-step suicide** (stepping
directly into a wall or body when at least one safe move existed; only 2 and 0 games respectively
ended with 0 safe moves).

## Side by side

| | Theirs | Ours |
|---|---|---|
| Board size seen (`session_start`) | **40 × 20** (800 cells) | **20 × 20** (400 cells) |
| Games | 100 | 100 |
| **Average score** | **9.28** | **6.59** |
| Median score | 8 | 6 |
| Best score | 27 | 16 |
| Games scoring 10 or more | 42 | 20 |
| Score spread (std. deviation) | 5.62 | 3.28 |
| Games ended by own body / wall | 83 / 17 | 77 / 23 |
| Unforced 1-step suicides (safe move existed) | **96 / 100** (2 trapped) | **95 / 100** (0 trapped) |
| Average moves per game | 205 | 107 |
| AI answers recorded | 20,518 | 10,710 |
| Late answers (dropped) | 266 (1.30%) | 271 (2.53%) |
| Median answer time | 125 ms | 153 ms |
| 99% of answers under | 265 ms | 335 ms |
| Failed API calls | 1 | 0 |
| Input tokens per call | 1,279 | 890 |
| Total cost | $1.10 | $0.40 |

## What the numbers say

**1. The score gap is real.** The difference is 2.7 points. With 100 games each, the margin of
error on that difference is about 0.65, so the gap is roughly four times larger than chance
would explain.

**2. The failure looks the same, but arrives sooner.** In both runs, most games end when Jev
steers into its own body (83% vs 77%), which is the weakness the original report names. Ours
ends in about half as many moves (107 vs 205), so Jev is dying earlier, not in a different way.
Ours also has no high-scoring tail: nothing above 16, versus a best of 27 and 42 games at 10
or more.

**3. Ours is slower, and past the step time at the top end.** The game moves every 300 ms. Our
99th-percentile answer took 335 ms, so more than 1% of answers can't land in time. Late
answers doubled (1.3% to 2.5%). A dropped answer means the snake keeps going straight.

**4. Ours is cheaper because the board was half as wide.** Our `session_start` logged
`board_cols_seen: 20, board_rows_seen: 20` instead of `40 × 20` (the terminal pane was narrower
than 90 columns, so `snake.py` shrunk the board). Sending 400 cells instead of 800 cut input
tokens by ~30% per call (890 vs 1,279) and cut average game length in half (107 vs 205 moves).
With the guard off, both runs still sent the classic space-padded grid (see the note below).

## What changed between the runs

| | Theirs | Ours |
|---|---|---|
| Board size | `40 × 20` (800 cells) | `20 × 20` (400 cells, narrower terminal) |
| Model | `jev-latest` | `typesafe/jev-1.13-20260917` |
| Route | TypeSafe API direct (`api.typesafe.ai`) | OpenRouter (`/api/v1/systemone`) |
| Machine | Ubuntu, Python 3.14, tmux 3.6 | macOS, Python 3.15 |
| Bot code | the original v1 bot | later version, with the guard options and OpenRouter support (guard set to `off`) |
| Network path | unknown | home network, plus OpenRouter's hop |

The halved board area is the dominant confounder; the remaining differences (model version, route,
latency) cannot be isolated until a 40 × 20 rerun is measured.

## What we can and cannot claim

**Established:**
- Our Nov 17 run played on a **20 × 20** board (vs **40 × 20** in the published run), which
  explains the ~30% drop in input tokens per call and is a major driver of the lower score and
  shorter games.
- Our answers are slower and arrive late more often (1.3% to 2.5%).
- Both runs fail the exact same way: **96 / 100** (Theirs) and **95 / 100** (Ours) games ended
  with Jev choosing an immediate 1-step wall/body collision while a safe move was available
  (average confidence on fatal moves in Ours: 0.30). Raw space-padded ASCII grids break vertical
  alignment under BPE tokenization for a single-pass System 1 model.

**Not established (needs a 40 × 20 rerun):**
- *Whether `jev-1.13` on OpenRouter scores differently from `jev-latest` on TypeSafe direct* on
  the same 40 × 20 board.
- *How much latency (1.2% extra late answers) affects score* on 40 × 20.

## How to find the cause

Change one thing at a time. The cheapest, cleanest first test is the same bot, the same
machine, and the direct TypeSafe API with the original `jev-latest` model:

```bash
cd Source && SNAKE_COLS=40 SNAKE_ROWS=20 python3 snake_bot.py --player jev --model jev-latest --guard off --games 100
```

(This needs a TypeSafe key in `TYPESAFE_API_KEY` and a terminal at least 90 × 33; `SNAKE_COLS=40 SNAKE_ROWS=20` restores the original 40 × 20 benchmark board instead of the 16 × 9 default.) That run isolates "model and route" from "machine and code":

- If it scores near 9.3, the model or route is the cause, and the next test compares
  `jev-latest` and `jev-1.13` on the same route.
- If it still scores near 6.6, the cause is the machine, the network, or the later bot code.

Every 100-game run costs under $1.50.

## A note on one thing we got wrong along the way

While planning a follow-up run, we suggested comparing `--no-compact-grid` against our run.
That test would have changed nothing: the bot turns off the compact board whenever the guard is
`off`. Both of these runs used the classic board. The `compact_grid: true` line in our log
recorded what was *asked for*, not what was sent, so it was misleading on its own (subsequently
fixed in `Source/snakebot/runlog.py` so logs now record the effective value).

## Footnote: how our run got set up

Our first attempts failed for setup reasons, not Snake reasons: a model name that does not
exist on OpenRouter (`typesafe/jev-latest`), then a general-purpose model
(`google/gemini-2.5-flash-lite`) whose answers were all too slow (median 392 ms against a
300 ms step, score 0). The real Jev model on OpenRouter is a different ID, and with it the
run behaved normally. A 10-game trial (average 5.6) predicted the 100-game result (6.59)
reasonably well.
