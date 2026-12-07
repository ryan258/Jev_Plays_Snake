# Why Jev Plays Like a Master Snake Player Now (Compared to Before)

Between our November 17 rerun and our December 7 runs, the **exact same model** (`typesafe/jev-1.13-20260917` via OpenRouter) went from averaging **6.59** (dying almost immediately in 95% of games) to filling **90.3% of the board** in a single **score-126, 4,967-move** game lasting nearly 25 minutes for **\$0.0588**.

The model weights did not change. What changed was **how the bot shows Jev the board** and **what deterministic safety checks sit around it**.

All numbers below were computed directly from the `.jsonl` logs in `Game Logs/` and `Outputs/`.

---

## The Progression at a Glance

| Stage | Run log | Board | Mode | Games | Avg score | Best score | Max board fill | Live AI calls | Forced 0 ms moves | Cost |
|---|---|---|---|---:|---:|---:|---:|---:|---:|---:|
| **Baseline (Theirs)** | `Game Logs/jev_20261107_190304_part*.jsonl` | 40×20 (800) | Raw (`off`) | 100 | 9.28 | 27 | 3.9% | 20,518 | 0 | \$1.10 |
| **Baseline (Ours)** | `Outputs/openrouter_20261117_094608.jsonl` | 20×20 (400) | Raw (`off`) | 100 | 6.59 | 16 | 5.0% | 10,710 | 0 | \$0.40 |
| **Perception only** | `Outputs/openrouter_20261207_104454.jsonl` + `105506.jsonl` | 16×9 (144) | `sense` | 6 | **16.83** | **23** | **18.8%** | 1,005 | 0 | \$0.029 |
| **Full hybrid guard** | `Outputs/openrouter_20261207_121530.jsonl` | 16×9 (144) | `full` | 1 | **126.0** | **126** | **90.3%** | 2,132 | 2,835 | \$0.059 |

> **Important distinction:** `--guard off` is the unassisted raw-board benchmark. `--guard sense` and `--guard full` are marked `"assisted": true` in every log and are not comparable 1-to-1 with raw-board scores. The point of comparing all three is to isolate *why* Jev used to fail—and how much comes from **perception** vs. **safety filtering**.

---

## 1. Before: Why Raw-Board Jev Kept Dying Early

In both 100-game raw-board runs (`--guard off`), Jev did not die because it got trapped in tight late-game coils. It died to **unforced 1-step blunders**:

- **96 / 100** games in the published 40×20 run ended with Jev stepping straight into a wall or its own body when at least one safe move existed (only 2 ended trapped).
- **95 / 100** games in our Nov 17 20×20 run ended the same way (0 ended trapped).

Why? Two compounding handicaps:

1. **BPE tokenization breaks 2D ASCII alignment.** Sending a space-padded grid of dots and letters (` . . . H . . `) groups runs of dots into variable-width tokens. A single-pass System 1 model (~150 ms, no chain-of-thought) cannot reliably line up column `x` on row `y` with column `x` on row `y ± 1`.
2. **No room for late-frame hiccups.** On a 300 ms tick, any answer past ~260 ms is dropped and the snake keeps going straight—often straight into a wall or body.

---

## 2. Leap 1 (`--guard sense`): Fixing Perception Alone Tripled Board Fill

Before adding any move filtering or pathfinder hints, we tested **perception alone** (`--guard sense`):

- **Zero move filtering:** every single one of the 1,005 moves across the two Dec 7 `sense` sessions offered all 3 non-reversal directions.
- **Zero pathfinder or flood-fill hints:** the verifier never runs (`plan()` is skipped entirely).
- **Zero forced short-circuits:** Jev made 100% of the moves live.

All `--guard sense` changed was the board representation (`Screen.sensor_text()` + `describe_sense_move()`):
- Explicit coordinates and relative vectors (`Head`, `Walls(U,D,L,R)`, `FoodDelta`, `FoodDist`, `TailDelta`).
- Unpadded rows (`Full 16x9` on boards ≤ 200 cells, or a centered 7×7 local crop on larger boards).
- Immediate 1-cell sensory facts per option (whether the adjacent square is empty, food, tail, wall, or body, and whether the step moves closer to food).

**Result on the exact same `typesafe/jev-1.13` model:**
- Scores across 6 games on 16×9: **17, 23, 16, 12, 16, 17** — average **16.83**, best **23** (length 27, **18.8%** of the board).
- That is **2.5×** our Nov 17 raw average (6.59) and **1.8×** the 40×20 baseline (9.28) on a board with less than one-fifth the cells—purely from removing the ASCII-tokenization blindfold.

**Where `sense` still hits a wall:** inspecting the final boards of `104454` (games 1 & 3) and `105506` (games 2 & 3) shows Jev no longer blundering randomly into walls—instead, it coils neatly around food and boxes itself into a 1-cell dead-end pocket. Local sensors can tell you whether the *next* square is clear, not whether stepping into it cuts off access to your own tail 8 moves later.

---

## 3. Leap 2 (`--guard full`): Pairing System 1 Intuition with Deterministic Topology

In `Outputs/openrouter_20261207_121530.jsonl`, we ran the same `typesafe/jev-1.13` model on the same 16×9 board with `--guard full`:

- **Score: 126** (final snake length **130 out of 144 cells — 90.3% board fill**).
- **Duration: 4,967 moves** (~24 minutes 50 seconds at 0.3 s/move).
- **Cost: \$0.0588** total (1.40M input tokens; only 1 API error and 27 late answers = 0.54%).

```text
B B B B B B B B B . . . T B B B
B . B B H N B B B . . . . B B B
B . B B B B B B B B B B B B B B
B . B B B . B B B B B B B B B B
B . B B B B B B B B B B B B B B
B . B B B B B B B B B B B B B B
B B B F B B B B B B B B B B B B
B B B B B B B B B B B B B B B B
B B B B B B B B B B B B B B B B
```
*Final frame of `openrouter_20261207_121530.jsonl` (move 4,967, score 126, length 130/144).*

### Honest attribution: what Jev did vs. what the harness did

It is important not to conflate a hybrid system with raw model capability. Here is the exact split from the log:

1. **Dead-end & collision filtering (`guard.py`):**
   - Drops immediate 1-step wall/body collisions (`safe`).
   - Runs a tail-reachability flood-fill check (`full`) and drops moves that trap the snake in a pocket where it can no longer reach its own tail.
   - Describes each surviving option with objective facts (clear steps straight, open flood-fill area, tail reachability, BFS food distance)—without telling Jev which move the verifier prefers (`[verifier preferred]` was removed).
2. **0 ms forced-move short-circuiting (`players/base.py`):**
   - Whenever only **1** safe, non-trapping move exists (which happens constantly once the snake fills > 50% of the board), the bot executes it immediately in **0 ms** without an API call.
   - In the 4,967-move game:
     - **2,835 moves (57.1%)** were 0 ms forced short-circuits.
     - **2,132 moves (42.9%)** were live Jev decisions (**1,510** two-way choices and **622** three-way choices, median response time **154.7 ms**).
3. **Why it survived 2,132 live choices:**
   - Every time the board opened up into a real 2-way or 3-way routing decision, Jev picked cleanly among the viable options at ~155 ms—and because the harness handled the 1-option corridors in 0 ms, Jev stayed well inside the 300 ms real-time tick for nearly 25 minutes straight.
   - When the game finally ended on move 4,967, `H` had **0 safe moves left**—every adjacent square was occupied by its own 130-segment body.

---

## The Takeaway

Jev did not suddenly learn graph search. Instead, three engineering lessons turned a score-6.6 baseline into a 90%-board-fill run on the **same model**:

1. **Fix perception before blaming reasoning.** Giving a fast System 1 model tokenizer-friendly coordinates and local sensors (`--guard sense`) more than doubled its score with zero move filtering and zero pathfinder hints.
2. **Don't ask a single-pass model to run BFS in its head.** Checking 1-step collisions and tail reachability is cheap, exact, and sub-millisecond in Python; letting the harness enforce hard invariants frees the model to focus on high-level routing choices.
3. **Skip the network when there is no real choice.** Short-circuiting forced 1-option turns cut API calls by **57%**, kept cost under **6 cents** for a 25-minute game, and eliminated late-answer deaths in tight corridors.

### Try each mode yourself

With [aliases.zsh](../aliases.zsh) loaded (`source aliases.zsh`):

- `snr 3` — raw board (`--guard off`), the original unassisted benchmark
- `sns 3` — perception-only sensor view (`--guard sense`), no filtering or pathfinder hints
- `snf 1` — full hybrid guard (`--guard full`), the mode behind the score-126 run
