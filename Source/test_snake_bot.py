"""Offline tests for snake_bot.py: no tmux, network or API key needed.

Run from this directory:  python3 -m unittest -v test_snake_bot
"""

import os
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from snakebot import cli
from snakebot import config as cfg
from snakebot import env as envmod
from snakebot import geometry as geo
from snakebot import guard as guard_mod
from snakebot import launcher
from snakebot import pathfinding as pf
from snakebot import report
from snakebot import runner
from snakebot import screen as scr
from snakebot.players import jev as jevmod
from snakebot.players import wire

# SGR background code per colour the game paints (40 + colour number).
PAINT = {"head": scr.HEAD, "neck": scr.NECK, "body": scr.BODY, "tail": scr.TAIL, "food": scr.FOOD}


def render(cols, rows, snake, food=None, score=0, extra=""):
    """A captured-screen string like the game's: a box of 2-column coloured cells, head first."""
    paint = {}
    for i, cell in enumerate(snake):
        kind = "head" if i == 0 else "neck" if i == 1 else "tail" if i == len(snake) - 1 else "body"
        paint[cell] = kind
    if food:
        paint[food] = "food"
    lines = ["┌" + "─" * (cols * 2) + "┐"]
    for y in range(rows):
        row = ""
        for x in range(cols):
            kind = paint.get((x, y))
            row += f"\x1b[{40 + PAINT[kind]}m  \x1b[0m" if kind else "  "
        lines.append("│" + row + "│")
    lines.append("└" + "─" * (cols * 2) + "┘")
    lines.append(f"Score: {score} {extra}")
    return "\n".join(lines)


def line_snake(length=cfg.START_LENGTH, y=2, head_x=None):
    """A straight snake heading right, head first."""
    head_x = length if head_x is None else head_x
    return [(head_x - i, y) for i in range(length)]


class ReadScreenTests(unittest.TestCase):
    def test_reads_every_cell_type(self):
        snake = line_snake()
        s = scr.read_screen(render(12, 6, snake, food=(8, 4)))
        self.assertEqual((s.cols, s.rows), (12, 6))
        self.assertEqual(s.head, snake[0])
        self.assertEqual(s.neck, snake[1])
        self.assertEqual(s.tail, snake[-1])
        self.assertEqual(s.food, (8, 4))
        self.assertEqual(s.heading(), geo.RIGHT)
        self.assertEqual(len(s.body) + 1, len(snake))
        self.assertTrue(s.complete())

    def test_no_board_means_none(self):
        self.assertIsNone(scr.read_screen("nothing to see here"))

    def test_game_over_and_pause_flags(self):
        snake = line_snake()
        self.assertTrue(scr.read_screen(render(12, 6, snake, extra="GAME OVER")).over)
        self.assertTrue(scr.read_screen(render(12, 6, snake, extra="PAUSED")).paused)

    def test_wrong_length_is_a_mid_redraw_read(self):
        s = scr.read_screen(render(12, 6, line_snake(), score=1))  # length should be START+1
        self.assertFalse(s.complete())

    def test_missing_neck_is_incomplete(self):
        s = scr.read_screen(render(12, 6, line_snake()))
        s.neck = None
        self.assertFalse(s.complete())

    def test_cell_ahead(self):
        s = scr.Screen()
        s.cols = s.rows = 5
        s.head, s.neck, s.tail = (0, 0), (1, 0), (2, 0)
        s.body = {(1, 0), (2, 0)}
        self.assertEqual(s.cell_ahead(geo.UP), "wall")
        self.assertEqual(s.cell_ahead(geo.LEFT), "wall")
        self.assertEqual(s.cell_ahead(geo.RIGHT), "body")
        self.assertEqual(s.cell_ahead(geo.DOWN), "safe")

    def test_sensor_text_uses_full_board_on_small_grids_and_crop_on_large(self):
        small = scr.read_screen(render(6, 6, [(0, 0), (1, 0), (2, 0), (3, 0)], food=(5, 5)))
        small_text = small.sensor_text()
        self.assertIn("Board=6x6", small_text)
        self.assertIn("Full 6x6", small_text)
        self.assertIn("FoodDelta=(+5,+5) FoodDist=10", small_text)
        grid = small_text.splitlines()[-6:]
        self.assertEqual(grid[0], "HNBT..")
        self.assertEqual(grid[5], ".....F")  # far corner is never clipped

        large = scr.read_screen(render(20, 14, [(5, 0), (4, 0), (3, 0), (2, 0)], food=(9, 4)))
        large_text = large.sensor_text(radius=2)
        self.assertIn("Board=20x14", large_text)
        self.assertIn("Walls(U=0,D=13,L=5,R=14)", large_text)
        self.assertIn("Local 5x5", large_text)
        crop = large_text.splitlines()[-5:]
        self.assertEqual(crop[0], "#####")  # above top wall
        self.assertEqual(crop[2][2], "H")    # head centered
        self.assertEqual(crop[2][1], "N")    # neck directly left of head


class TrackerTests(unittest.TestCase):
    def test_rebuild_orders_a_bent_snake_from_the_head(self):
        cells = {(0, 0), (1, 0), (2, 0), (2, 1)}
        self.assertEqual(pf.rebuild((2, 1), cells), [(2, 1), (2, 0), (1, 0), (0, 0)])

    def test_tracker_follows_a_move(self):
        t = pf.Tracker()
        s1 = scr.read_screen(render(12, 6, line_snake()))
        t.update(s1)
        moved = [(c[0] + 1, c[1]) for c in line_snake()]
        s2 = scr.read_screen(render(12, 6, moved))
        self.assertTrue(t.update(s2))
        self.assertEqual(t.snake, moved)
        self.assertFalse(t.update(s2))  # same frame again: nothing moved


class PlannerTests(unittest.TestCase):
    def test_heads_for_the_food(self):
        snake = [(3, 2), (2, 2), (1, 2), (0, 2)]
        self.assertEqual(pf.plan(snake, (6, 2), 10, 5, restless=False), (4, 2))

    def test_never_moves_into_a_wall_or_the_body(self):
        snake = [(5, 0), (4, 0), (3, 0), (2, 0)]  # on the top edge, heading right
        for food in (None, (5, 4), (0, 0)):
            nxt = pf.plan(snake, food, 10, 5, restless=False)
            self.assertTrue(0 <= nxt[0] < 10 and 0 <= nxt[1] < 5, nxt)
            self.assertNotIn(nxt, snake[:-1])

    def test_no_move_when_boxed_in(self):
        # Head in a corner of a 2x3 board, both its neighbours are body: nowhere to go.
        snake = [(0, 0), (1, 0), (1, 1), (0, 1), (0, 2)]
        self.assertIsNone(pf.plan(snake, None, 2, 3, restless=False))


class GuardTests(unittest.TestCase):
    def setUp(self):
        # Snake along the top edge heading right: Up is a wall, Left is the reversal.
        self.s = scr.read_screen(render(12, 6, [(5, 0), (4, 0), (3, 0), (2, 0)], food=(9, 4)))

    def options(self, guard):
        return set(guard_mod.analyze_candidates(self.s, pf.Tracker(), 0, guard=guard)[0])

    def test_off_offers_every_non_reversal_move(self):
        self.assertEqual(self.options("off"), {"Up", "Down", "Right"})

    def test_off_skips_the_verifier(self):
        with mock.patch.object(guard_mod, "plan", side_effect=AssertionError("verifier ran")):
            self.options("off")

    def test_prompt_keeps_every_move_but_flags_the_wall(self):
        opts, descriptions, _fallback = guard_mod.analyze_candidates(self.s, pf.Tracker(), 0, guard="prompt")
        self.assertEqual(set(opts), {"Up", "Down", "Right"})
        self.assertIn("DANGER", descriptions["Up"])
        for desc in descriptions.values():
            self.assertNotIn("[verifier preferred]", desc)

    def test_sense_offers_every_move_with_local_sensors_and_skips_verifier(self):
        with mock.patch.object(guard_mod, "plan", side_effect=AssertionError("verifier ran")):
            opts, descriptions, fallback = guard_mod.analyze_candidates(self.s, pf.Tracker(), 0, guard="sense")
        self.assertEqual(set(opts), {"Up", "Down", "Right"})
        self.assertEqual(fallback, geo.RIGHT)
        self.assertIn("wall (crash)", descriptions["Up"])
        self.assertIn("closer to food", descriptions["Right"])
        self.assertIn("closer to food", descriptions["Down"])

    def test_safe_and_full_drop_the_wall_move(self):
        self.assertEqual(self.options("safe"), {"Down", "Right"})
        self.assertEqual(self.options("full"), {"Down", "Right"})
        for g in ("safe", "full"):
            _, descriptions, _ = guard_mod.analyze_candidates(self.s, pf.Tracker(), 0, guard=g)
            for desc in descriptions.values():
                self.assertNotIn("[verifier preferred]", desc)


class DotenvTests(unittest.TestCase):
    def load(self, content):
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / ".env"
            path.write_text(content)
            with mock.patch.dict(os.environ, {}, clear=False):
                for k in ("T_PLAIN", "T_QUOTED", "T_HASH", "T_INLINE", "T_EXPORT", "T_SET"):
                    os.environ.pop(k, None)
                os.environ["T_SET"] = "keep"
                envmod.load_dotenv(path)
                return {k: os.environ.get(k) for k in
                        ("T_PLAIN", "T_QUOTED", "T_HASH", "T_INLINE", "T_EXPORT", "T_SET")}

    def test_parsing(self):
        got = self.load("# comment\nT_PLAIN=abc\nT_QUOTED=\"a # b\"\nT_HASH=ab#cd\n"
                        "T_INLINE=xyz # note\nexport T_EXPORT=1\nT_SET=overwritten\n")
        self.assertEqual(got["T_PLAIN"], "abc")
        self.assertEqual(got["T_QUOTED"], "a # b")
        self.assertEqual(got["T_HASH"], "ab#cd")  # a "#" inside a value is not a comment
        self.assertEqual(got["T_INLINE"], "xyz")
        self.assertEqual(got["T_EXPORT"], "1")
        self.assertEqual(got["T_SET"], "keep")  # already-set variables win


class ReplyParsingTests(unittest.TestCase):
    OPTS = ["Up", "Down", "Right"]

    @staticmethod
    def chat(content, **usage):
        return {"choices": [{"message": {"content": content}}], "usage": usage}

    def test_chat_json_reply(self):
        ans, tokens, cost = wire.parse_chat(self.chat('{"plan": "go down", "move": "down"}',
                                                    prompt_tokens=100, cost=0.5), self.OPTS)
        self.assertEqual(ans["choice"], "Down")
        self.assertEqual(ans["plan"], "go down")
        self.assertEqual((tokens, cost), (100, 0.5))

    def test_chat_code_fenced_json(self):
        ans, _, _ = wire.parse_chat(self.chat('```json\n{"move": "Right"}\n```'), self.OPTS)
        self.assertEqual(ans["choice"], "Right")

    def test_chat_prose_naming_one_direction(self):
        ans, _, _ = wire.parse_chat(self.chat("I would go Right."), self.OPTS)
        self.assertEqual(ans["choice"], "Right")

    def test_chat_prose_naming_two_directions_is_rejected(self):
        with self.assertRaises(ValueError):
            wire.parse_chat(self.chat("Up looks bad, so Down."), self.OPTS)

    def test_chat_json_with_a_bad_move_does_not_fall_back_to_the_plan_text(self):
        with self.assertRaises(ValueError):
            wire.parse_chat(self.chat('{"plan": "go Right", "move": "Left"}'), self.OPTS)

    def test_chat_move_outside_the_offered_options_is_rejected(self):
        with self.assertRaises(ValueError):
            wire.parse_chat(self.chat('{"move": "Left"}'), self.OPTS)

    def test_systemone_reply(self):
        payload = {"answers": {"move": {"choice": "Up", "confidence": 0.8,
                                        "probabilities": {"Up": 0.8}}},
                   "usage": {"input_tokens": 1000}}
        ans, tokens, cost = wire.parse_systemone(payload, ["Up", "Down"])
        self.assertEqual((ans["choice"], tokens), ("Up", 1000))
        self.assertAlmostEqual(cost, 1000 * cfg.PRICE_PER_TOKEN)

    def test_systemone_rejects_an_unoffered_choice_and_a_missing_answer(self):
        payload = {"answers": {"move": {"choice": "Left", "confidence": 1}}}
        with self.assertRaises(ValueError):
            wire.parse_systemone(payload, ["Up", "Down"])
        with self.assertRaises(KeyError):
            wire.parse_systemone({}, ["Up"])


class PlayerFlowTests(unittest.TestCase):
    """The shared request flow, with the network call stubbed out."""

    def make(self, guard="off"):
        env = {"TYPESAFE_API_KEY": "test-key"}
        with mock.patch.dict(os.environ, env):
            return jevmod.JevPlayer("unused.txt", "jev-latest", guard=guard)

    def frame(self):
        return scr.read_screen(render(12, 6, [(5, 2), (4, 2), (3, 2), (2, 2)], food=(9, 2)))

    def test_good_answer_returns_a_direction_and_resets_the_error_count(self):
        p = self.make()
        p.errors_in_a_row = 3
        reply = {"answers": {"move": {"choice": "Right", "confidence": 0.9}},
                 "usage": {"input_tokens": 50}, "model": "jev-test"}
        with mock.patch.object(p, "post", return_value=(200, reply)):
            d, info = p.choose(self.frame())
        self.assertEqual(d, geo.RIGHT)
        self.assertEqual(p.errors_in_a_row, 0)
        self.assertEqual(info["input_tokens"], 50)

    def test_sense_mode_sends_sensor_text_and_does_not_short_circuit(self):
        p = self.make(guard="sense")
        reply = {"answers": {"move": {"choice": "Right", "confidence": 0.8}},
                 "usage": {"input_tokens": 75}, "model": "jev-test"}
        with mock.patch.object(p, "post", return_value=(200, reply)):
            d, info = p.choose(self.frame())
        self.assertEqual(d, geo.RIGHT)
        self.assertIn("Full 12x6", info["board"])
        self.assertFalse(info.get("forced", False))

    def test_full_guard_caps_timeout_to_step_budget_and_short_circuits_zero_budget_must_turn(self):
        p = self.make(guard="full")
        seen_timeouts = []
        reply = {"answers": {"move": {"choice": "Right", "confidence": 0.9}},
                 "usage": {"input_tokens": 50}, "model": "jev-test"}
        def fake_post(body, timeout):
            seen_timeouts.append(timeout)
            return 200, reply
        # Normal frame (not must-turn): capped well below 1.0s, but >= 0.45s to avoid TLS reconnect cascades.
        with mock.patch.object(p, "post", side_effect=fake_post):
            p.choose(self.frame(), step_budget=0.26)
        self.assertEqual(seen_timeouts, [0.45])

        # Must-turn frame caught mid-tick (budget=0.0): instant 0 ms safe fallback, no API call.
        wall_frame = scr.read_screen(render(12, 6, [(11, 2), (10, 2), (9, 2), (8, 2)], food=(5, 2)))
        with mock.patch.object(p, "post", side_effect=AssertionError("should not call API")):
            d, info = p.choose(wall_frame, step_budget=0.0)
        self.assertIn(d, (geo.UP, geo.DOWN))
        self.assertTrue(info.get("fallback_used"))
        self.assertTrue(info.get("forced"))

    def test_ten_failures_in_a_row_stop_the_run(self):
        p = self.make()
        with mock.patch.object(p, "post", return_value=(500, {"detail": "boom"})):
            for _ in range(cfg.MAX_ERRORS_IN_A_ROW):
                d, info = p.choose(self.frame())
                self.assertIsNone(d)
                self.assertIn("error", info)
        self.assertIn("failed 10 calls in a row", p.stop)

    def test_bad_key_and_no_credits_stop_at_once(self):
        for status, words in ((401, "rejected the API key"), (402, "out of API credits")):
            p = self.make()
            with mock.patch.object(p, "post", return_value=(status, {"detail": "x"})):
                p.choose(self.frame())
            self.assertIn(words, p.stop)

    def test_network_error_is_counted_not_raised(self):
        p = self.make()
        with mock.patch.object(p, "post", side_effect=OSError("down")):
            d, info = p.choose(self.frame())
        self.assertIsNone(d)
        self.assertEqual(p.errors_in_a_row, 1)
        self.assertIn("OSError", info["error"])


class LauncherTests(unittest.TestCase):
    def test_small_terminals_are_refused_and_big_ones_pass(self):
        self.assertIsNone(launcher.size_problem(cfg.MIN_TERMINAL_COLS, cfg.MIN_TERMINAL_ROWS))
        self.assertIsNone(launcher.size_problem(200, 60))
        for cols, rows in ((74, 8), (cfg.MIN_TERMINAL_COLS - 1, 60), (200, cfg.MIN_TERMINAL_ROWS - 1)):
            message = launcher.size_problem(cols, rows)
            self.assertIn(f"{cols} x {rows}", message)


class WallpaperTests(unittest.TestCase):
    def test_save_wallpaper_writes_all_art_eras_and_png_export_html(self):
        shot = {
            "text": render(6, 6, [(3, 3), (2, 3), (1, 3), (0, 3)], food=(5, 1), score=12, extra="YOU WIN"),
            "game": 1, "games": 3, "score": 12, "cause": "won", "moves": 42, "time": "2026-12-07 10:30:00",
        }
        with tempfile.TemporaryDirectory() as d:
            base = Path(d) / "demo"
            svg_path, html_path = report.save_wallpaper(base, shot, "OpenRouter", style="ukiyoe")
            self.assertTrue(svg_path.exists())
            self.assertTrue(html_path.exists())
            svg = svg_path.read_text()
            self.assertIn('viewBox="0 0 2560 1440"', svg)
            self.assertIn('filter="url(#woodgrain)"', svg)
            self.assertNotIn("<text", svg)
            viewer = html_path.read_text()
            self.assertIn("Download PNG (2560&times;1440)", viewer)
            self.assertIn('data-tone="brightness"', viewer)
            self.assertIn("ctx.filter = toneFilter()", viewer)
            self.assertEqual(len(cfg.WALLPAPER_STYLES), 20)
            for era in cfg.WALLPAPER_STYLES:
                self.assertIn(f'id="tpl-{era}"', viewer)
                svg_era = report.screen_to_art_svg(scr.read_screen(shot["text"]), style=era, won=True)
                self.assertIn('viewBox="0 0 2560 1440"', svg_era)
                self.assertNotIn("<text", svg_era)

    def test_rerender_wallpaper_reads_saved_ans_file(self):
        with tempfile.TemporaryDirectory() as d:
            ans = Path(d) / "run_best.ans"
            ans.write_text(render(16, 9, [(8, 4), (7, 4), (6, 4), (5, 4)], food=(12, 2), score=5))
            svg_path, html_path = report.rerender_wallpaper(ans, style="rothko")
            self.assertEqual(svg_path.name, "run_wallpaper.svg")
            self.assertTrue(html_path.exists())
            self.assertIn('filter="url(#velvet)"', svg_path.read_text())

    def test_build_gallery_generates_index_and_cached_era_svgs(self):
        with tempfile.TemporaryDirectory() as d:
            out = Path(d)
            ans = out / "openrouter_20261207_105506_best.ans"
            ans.write_text(
                "Snake: best game of the run (OpenRouter)\n"
                "Game 3 of 3: score 17, ended by body after 176 moves, 2026-12-07 10:57:21\n\n"
                + render(16, 9, [(8, 4), (7, 4), (6, 4), (5, 4)], food=(12, 2), score=17)
            )
            (out / "openrouter_20261207_105506_best.html").write_text("<html></html>")
            index_path, count = report.build_gallery(out, default_style="ukiyoe")
            self.assertEqual(count, 1)
            self.assertTrue(index_path.exists())
            page = index_path.read_text()
            self.assertIn('closedby="any"', page)
            self.assertIn("openrouter_20261207_105506", page)
            self.assertIn('"defaultStyle": "ukiyoe"', page)
            self.assertIn("--tone-filter", page)
            self.assertIn("TONE_SPECS", page)
            self.assertIn("Download PNG", page)
            self.assertIn('id="favFilter"', page)
            self.assertIn('id="confirm-delete"', page)
            self.assertIn('id="pruneBtn"', page)
            self.assertIn('id="helpBtn"', page)
            self.assertIn('id="shortcuts-dialog"', page)
            self.assertIn("gridColumnCount", page)
            for era in cfg.WALLPAPER_STYLES:
                self.assertTrue((out / "_gallery" / f"openrouter_20261207_105506_{era}.svg").exists())
                self.assertTrue((out / "_gallery" / f"openrouter_20261207_105506_{era}.svg.js").exists())

    def test_stars_and_delete_runs_clean_files_and_rebuild_index(self):
        with tempfile.TemporaryDirectory() as d:
            out = Path(d)
            for stem, score in (("run_keep", 42), ("run_drop", 5)):
                (out / f"{stem}_best.ans").write_text(
                    f"Snake: best game of the run (algorithm)\n"
                    f"Game 1 of 1: score {score}, ended by wall after 20 moves, 2026-12-08 10:00:00\n\n"
                    + render(16, 9, [(8, 4), (7, 4), (6, 4), (5, 4)], food=(12, 2), score=score)
                )
                (out / f"{stem}_best.html").write_text("<html></html>")
                (out / f"{stem}.txt").write_text("log")
                (out / f"{stem}.jsonl").write_text("{}\n")
            report.save_stars(out, ["run_keep", "run_drop"])
            index_path, count = report.build_gallery(out)
            self.assertEqual(count, 2)
            self.assertIn('"stars": ["run_drop", "run_keep"]', index_path.read_text())

            deleted, remaining = report.delete_runs(out, ["run_drop", "../escape"])
            self.assertGreater(deleted, 4)
            self.assertEqual(remaining, 1)
            self.assertFalse((out / "run_drop_best.ans").exists())
            self.assertFalse((out / "run_drop.jsonl").exists())
            self.assertEqual(list((out / "_gallery").glob("run_drop_*.svg*")), [])
            self.assertTrue((out / "run_keep_best.ans").exists())
            self.assertEqual(report.load_stars(out), {"run_keep"})
            page = (out / "index.html").read_text()
            self.assertIn("run_keep", page)
            self.assertNotIn("run_drop", page)

    def test_mid_game_stop_saves_snapshot_and_rebuilds_gallery(self):
        with tempfile.TemporaryDirectory() as d:
            out = Path(d)
            frame = render(16, 9, line_snake(cfg.START_LENGTH + 1), food=(12, 2), score=1)
            captures = iter([frame, None])

            class DummyLog:
                path = None
                text_path = None
                def write(self, *args, **kwargs):
                    pass

            class DummyPlayer:
                def choose(self, s, step_budget=None):
                    return (1, 0), {"choice": "Right", "options": ["Right"]}

            with mock.patch.object(runner, "capture", side_effect=lambda _: next(captures, None)), \
                 mock.patch.object(runner, "press"):
                runner.play(
                    "pane", max_games=0, hold=False, player=DummyPlayer(), log=DummyLog(),
                    settings={"game": {}}, shot_base=out / "algorithm_20261208_101508",
                )

            self.assertTrue((out / "algorithm_20261208_101508_best.ans").exists())
            self.assertTrue((out / "algorithm_20261208_101508_best.html").exists())
            self.assertTrue((out / "index.html").exists())
            page = (out / "index.html").read_text()
            self.assertIn("algorithm_20261208_101508", page)


class StreamLogTests(unittest.TestCase):
    def test_format_stream_line_covers_live_forced_late_and_error(self):
        live = runner.format_stream_line(
            1, 7, 3,
            {
                "options": ["Up", "Right"],
                "answer": {"choice": "Right", "confidence": 0.82, "probabilities": {"Right": 0.88, "Up": 0.12}},
                "response_ms": 142.3,
                "input_tokens": 684,
            },
            pressed="Right",
        )
        self.assertIn("G1 #007 s=3", live)
        self.assertIn("[Up,Right] -> Right", live)
        self.assertIn("conf 0.82", live)
        self.assertIn("R:88% U:12%", live)
        self.assertIn("142ms", live)
        self.assertIn("684t", live)
        self.assertIn("key:Right", live)

        forced = runner.format_stream_line(1, 8, 3, {"options": ["Right"], "forced": True}, pressed=None)
        self.assertIn("[FORCED 0ms]", forced)

        late = runner.format_stream_line(
            1, 9, 3,
            {"options": ["Up", "Down"], "answer": {"choice": "Up"}, "response_ms": 312.0},
            pressed=None, late_reason_str="snake moved",
        )
        self.assertIn("LATE (snake moved)", late)

        err = runner.format_stream_line(1, 10, 3, {"options": ["Up"], "error": "timeout"}, pressed=None)
        self.assertIn("ERROR: timeout", err)


class DemoGridTests(unittest.TestCase):
    def test_parse_grid_and_cli_demo_flags(self):
        self.assertEqual(cli.parse_grid("5x5"), (5, 5))
        self.assertEqual(cli.parse_grid("16×9"), (16, 9))
        for bad in ("4x5", "5x4", "abc", "5x"):
            with self.assertRaises(ValueError):
                cli.parse_grid(bad)
        args = cli.build_parser().parse_args(["--demo"])
        self.assertTrue(args.demo)
        args2 = cli.build_parser().parse_args(["--grid", "5x5"])
        self.assertEqual(args2.grid, "5x5")

    def test_5x5_game_screen_and_launcher_size(self):
        import snake as snake_game
        g = snake_game.Game(5, 5)
        self.assertEqual((g.cols, g.rows), (5, 5))
        self.assertEqual(len(g.snake), snake_game.START_LENGTH)
        self.assertTrue(all(0 <= x < 5 and 0 <= y < 5 for x, y in g.snake))
        g.step()
        self.assertFalse(g.over)
        frame = render(5, 5, list(g.snake), food=g.food, score=g.score)
        s = scr.read_screen(frame)
        self.assertEqual((s.cols, s.rows), (5, 5))
        self.assertTrue(s.complete())
        self.assertIsNone(launcher.size_problem(44, 18, board_cols=5, board_rows=5))


if __name__ == "__main__":
    unittest.main()
