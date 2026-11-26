#!/usr/bin/env python3
"""Parallel benchmark runner for Connect-4 (Easy CPU vs Hard Expectiminimax CPU)."""

import argparse
import concurrent.futures
import importlib.util
import json
import os
import random
import statistics
import time
from pathlib import Path
import numpy as np


GAME_FILE = Path(__file__).resolve().parent / "Final Connect-4.py"
_C4_MODULE = None


def _load_game_module():
    global _C4_MODULE
    if _C4_MODULE is None:
        spec = importlib.util.spec_from_file_location("final_connect4", GAME_FILE)
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        _C4_MODULE = module
    return _C4_MODULE


def run_single_game(args):
    """Run one complete CPU-vs-CPU game and return per-game metrics."""
    game_id, rows, cols, wins, p1_level, p2_level, depth, max_plies, seed = args
    c4 = _load_game_module()

    if seed is not None:
        random.seed(seed)
        np.random.seed(seed)

    game = c4.Game()
    game.rows = rows
    game.cols = cols
    game.wins = wins
    game.turn = 0
    game.game_over = False
    game.mat = np.zeros((rows, cols))

    levels = {0: p1_level, 1: p2_level}
    move_times = {1: [], 2: []}
    drops = {1: 0, 2: 0}
    pops = {1: 0, 2: 0}

    plies = 0
    winner = 0
    self_sabotage = False
    timed_out = False

    t_game_start = time.perf_counter()

    while plies < max_plies:
        player = game.turn + 1
        level = levels[game.turn]

        while True:
            t_move_start = time.perf_counter()
            col, pop = c4.computer_move(game, level=level, depth=depth)
            move_elapsed = time.perf_counter() - t_move_start
            if c4.check_move(game, col, pop):
                break

        move_times[player].append(move_elapsed)
        if pop:
            pops[player] += 1
        else:
            drops[player] += 1

        game.mat = c4.apply_move(game, col, pop)
        plies += 1

        winner = c4.check_victory(game)
        if winner != 0:
            if pop and winner in (1, 2) and winner != player:
                self_sabotage = True
            break

        game.turn = (game.turn + 1) % 2
    else:
        timed_out = True
        winner = 3  # Treat max-plies cutoff as draw

    game_duration = time.perf_counter() - t_game_start

    return {
        "game_id": game_id,
        "winner": winner,  # 1 = P1, 2 = P2, 3 = Draw
        "plies": plies,
        "duration_s": game_duration,
        "self_sabotage": self_sabotage,
        "timed_out": timed_out,
        "p1_drops": drops[1],
        "p1_pops": pops[1],
        "p2_drops": drops[2],
        "p2_pops": pops[2],
        "p1_move_times_s": move_times[1],
        "p2_move_times_s": move_times[2],
    }


def level_label(level):
    return "Easy CPU (Random)" if level == 1 else "Hard CPU (Expectiminimax)"


def summarize(results, wall_time_s, p1_level, p2_level, depth, workers, rows, cols, wins):
    total = len(results)
    p1_wins = sum(1 for r in results if r["winner"] == 1)
    p2_wins = sum(1 for r in results if r["winner"] == 2)
    draws = sum(1 for r in results if r["winner"] == 3)
    sabotages = sum(1 for r in results if r["self_sabotage"])
    timeouts = sum(1 for r in results if r["timed_out"])

    plies_list = [r["plies"] for r in results]
    durations = [r["duration_s"] for r in results]
    p1_times = [t for r in results for t in r["p1_move_times_s"]]
    p2_times = [t for r in results for t in r["p2_move_times_s"]]

    p1_drops = sum(r["p1_drops"] for r in results)
    p1_pops = sum(r["p1_pops"] for r in results)
    p2_drops = sum(r["p2_drops"] for r in results)
    p2_pops = sum(r["p2_pops"] for r in results)

    def time_stats(times):
        if not times:
            return {"mean_ms": 0.0, "median_ms": 0.0, "max_ms": 0.0}
        return {
            "mean_ms": statistics.mean(times) * 1000.0,
            "median_ms": statistics.median(times) * 1000.0,
            "max_ms": max(times) * 1000.0,
        }

    return {
        "config": {
            "games": total,
            "workers": workers,
            "board": f"{rows}x{cols}",
            "connect_n": wins,
            "depth": depth,
            "player_1": level_label(p1_level),
            "player_2": level_label(p2_level),
        },
        "outcomes": {
            "p1_wins": p1_wins,
            "p1_win_rate_pct": (p1_wins / total * 100.0) if total else 0.0,
            "p2_wins": p2_wins,
            "p2_win_rate_pct": (p2_wins / total * 100.0) if total else 0.0,
            "draws": draws,
            "draw_rate_pct": (draws / total * 100.0) if total else 0.0,
            "self_sabotage_wins": sabotages,
            "max_plies_timeouts": timeouts,
        },
        "plies": {
            "mean": statistics.mean(plies_list) if plies_list else 0.0,
            "median": statistics.median(plies_list) if plies_list else 0.0,
            "min": min(plies_list) if plies_list else 0,
            "max": max(plies_list) if plies_list else 0,
        },
        "actions": {
            "p1_drops": p1_drops,
            "p1_pops": p1_pops,
            "p1_pop_rate_pct": (p1_pops / (p1_drops + p1_pops) * 100.0) if (p1_drops + p1_pops) else 0.0,
            "p2_drops": p2_drops,
            "p2_pops": p2_pops,
            "p2_pop_rate_pct": (p2_pops / (p2_drops + p2_pops) * 100.0) if (p2_drops + p2_pops) else 0.0,
        },
        "timing": {
            "wall_time_s": wall_time_s,
            "games_per_sec": (total / wall_time_s) if wall_time_s > 0 else 0.0,
            "avg_game_duration_s": statistics.mean(durations) if durations else 0.0,
            "p1_move_time": time_stats(p1_times),
            "p2_move_time": time_stats(p2_times),
        },
    }


def print_report(summary):
    cfg = summary["config"]
    out = summary["outcomes"]
    plies = summary["plies"]
    act = summary["actions"]
    tim = summary["timing"]

    print("=" * 60)
    print("Connect-4 Parallel Benchmark Results")
    print("=" * 60)
    print(f"Games:        {cfg['games']} (workers: {cfg['workers']})")
    print(f"Board:        {cfg['board']} (connect {cfg['connect_n']}), search depth: {cfg['depth']}")
    print(f"Player 1:     {cfg['player_1']}")
    print(f"Player 2:     {cfg['player_2']}")
    print("-" * 60)
    print("Outcomes:")
    print(f"  Player 1 wins:   {out['p1_wins']:4d} ({out['p1_win_rate_pct']:5.1f}%)")
    print(f"  Player 2 wins:   {out['p2_wins']:4d} ({out['p2_win_rate_pct']:5.1f}%)")
    print(f"  Draws:           {out['draws']:4d} ({out['draw_rate_pct']:5.1f}%)")
    print(f"  Self-sabotages:  {out['self_sabotage_wins']:4d} | Max-plies cutoffs: {out['max_plies_timeouts']}")
    print("-" * 60)
    print("Game Length (plies):")
    print(f"  Mean: {plies['mean']:.2f} | Median: {plies['median']:.1f} | Min: {plies['min']} | Max: {plies['max']}")
    print("-" * 60)
    print("Action Breakdown:")
    print(f"  Player 1: {act['p1_drops']} drops, {act['p1_pops']} pops ({act['p1_pop_rate_pct']:.1f}% pop)")
    print(f"  Player 2: {act['p2_drops']} drops, {act['p2_pops']} pops ({act['p2_pop_rate_pct']:.1f}% pop)")
    print("-" * 60)
    print("Timing:")
    print(f"  Wall time:         {tim['wall_time_s']:.2f}s ({tim['games_per_sec']:.2f} games/s)")
    print(f"  Avg game duration: {tim['avg_game_duration_s']:.2f}s")
    p1t = tim["p1_move_time"]
    p2t = tim["p2_move_time"]
    print(f"  P1 move time:      mean {p1t['mean_ms']:.2f} ms | median {p1t['median_ms']:.2f} ms | max {p1t['max_ms']:.2f} ms")
    print(f"  P2 move time:      mean {p2t['mean_ms']:.2f} ms | median {p2t['median_ms']:.2f} ms | max {p2t['max_ms']:.2f} ms")
    print("=" * 60)


def main():
    parser = argparse.ArgumentParser(description="Run parallel Connect-4 CPU vs CPU benchmarks.")
    parser.add_argument("-n", "--games", type=int, default=20, help="Number of games to simulate (default: 20)")
    parser.add_argument("-w", "--workers", type=int, default=os.cpu_count() or 1, help="Parallel worker processes (default: CPU count)")
    parser.add_argument("-d", "--depth", type=int, default=3, help="Expectiminimax search depth (default: 3)")
    parser.add_argument("--rows", type=int, default=6, help="Board rows (default: 6)")
    parser.add_argument("--cols", type=int, default=7, help="Board columns (default: 7)")
    parser.add_argument("--wins", type=int, default=4, help="Connected discs needed to win (default: 4)")
    parser.add_argument("--max-plies", type=int, default=200, help="Max plies before calling a draw (default: 200)")
    parser.add_argument("--p1-level", type=int, choices=[1, 2], default=1, help="Player 1 level: 1=Easy, 2=Hard (default: 1)")
    parser.add_argument("--p2-level", type=int, choices=[1, 2], default=2, help="Player 2 level: 1=Easy, 2=Hard (default: 2)")
    parser.add_argument("--seed", type=int, default=None, help="Base random seed for reproducibility")
    parser.add_argument("--json", type=str, default=None, help="Optional path to write full JSON metrics")
    args = parser.parse_args()

    tasks = [
        (
            i + 1,
            args.rows,
            args.cols,
            args.wins,
            args.p1_level,
            args.p2_level,
            args.depth,
            args.max_plies,
            None if args.seed is None else args.seed + i,
        )
        for i in range(args.games)
    ]

    t_start = time.perf_counter()
    results = []
    with concurrent.futures.ProcessPoolExecutor(max_workers=args.workers) as executor:
        for res in executor.map(run_single_game, tasks):
            results.append(res)
    wall_time = time.perf_counter() - t_start

    summary = summarize(
        results,
        wall_time,
        args.p1_level,
        args.p2_level,
        args.depth,
        args.workers,
        args.rows,
        args.cols,
        args.wins,
    )
    print_report(summary)

    if args.json:
        payload = {
            "summary": summary,
            "games": [
                {k: v for k, v in r.items() if not k.endswith("_move_times_s")}
                for r in results
            ],
        }
        with open(args.json, "w", encoding="utf-8") as f:
            json.dump(payload, f, indent=2)
        print(f"Saved JSON metrics to {args.json}")


if __name__ == "__main__":
    main()
