#!/usr/bin/env python3
"""Parallel benchmark runner for Connect-4 (Easy CPU vs Hard Expectiminimax CPU)."""

import argparse
import concurrent.futures
import json
import os
import random
import statistics
import time
import numpy as np


from agents import computer_move
from game_engine import Game, apply_move, check_move, check_victory, clone_game, get_valid_moves


def new_game(rows, cols, wins):
    game = Game()
    game.rows, game.cols, game.wins = rows, cols, wins
    game.turn = 0
    game.mat = np.zeros((rows, cols))
    return game


def run_single_game(args):
    """Run one complete CPU-vs-CPU game and return per-game metrics."""
    game_id, rows, cols, wins, p1_level, p2_level, depth, max_plies, seed = args

    if seed is not None:
        random.seed(seed)
        np.random.seed(seed)

    game = new_game(rows, cols, wins)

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
            col, pop = computer_move(game, level=level, depth=depth)
            move_elapsed = time.perf_counter() - t_move_start
            if check_move(game, col, pop):
                break

        move_times[player].append(move_elapsed)
        if pop:
            pops[player] += 1
        else:
            drops[player] += 1

        game.mat = apply_move(game, col, pop)
        plies += 1

        winner = check_victory(game)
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
    return {1: "Random", 2: "Expectiminimax", 3: "Alpha-beta minimax", 4: "Expectiminimax v2", 5: "Expectiminimax vs deterministic minimax"}[level]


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


def time_positions(args):
    """Sample live positions along random legal trajectories; time search only."""
    seed = 571 if args.seed is None else args.seed
    random.seed(seed)
    game = new_game(args.rows, args.cols, args.wins)
    records = []
    levels = (2, 4) if args.compare_pruning else (3, 2)
    agreements = 0
    for index in range(args.positions):
        # Space samples apart and restart immediately after terminal positions.
        for _ in range(random.randint(4, 12)):
            move = random.choice(get_valid_moves(game))
            apply_move(game, *move)
            if check_victory(game):
                game = new_game(args.rows, args.cols, args.wins)
            else:
                game.turn = 1 - game.turn

        record = {"board": game.mat.astype(int).tolist(), "player": game.turn + 1}
        order = levels if index % 2 == 0 else reversed(levels)
        for level in order:
            state = clone_game(game)
            start = time.perf_counter_ns()
            col, pop = computer_move(state, level, args.depth)
            elapsed_ms = (time.perf_counter_ns() - start) / 1_000_000
            if state.turn != game.turn or not np.array_equal(state.mat, game.mat):
                raise RuntimeError("Search modified its input position")
            if not check_move(game, col, pop):
                raise RuntimeError("Search returned an illegal move")
            record[level_label(level)] = {
                "column": int(col) + 1, "action": "pop" if pop else "drop", "ms": elapsed_ms
            }
        first, second = (record[level_label(level)] for level in levels)
        agreements += (first["column"], first["action"]) == (second["column"], second["action"])
        records.append(record)

    print(f"{len(records)} shared positions | depth {args.depth} | seed {seed}")
    print(f"Identical moves: {agreements}/{len(records)}")
    for level in levels:
        name = level_label(level)
        times = [record[name]["ms"] for record in records]
        print(f"{name}: mean {statistics.mean(times):.3f} ms, median {statistics.median(times):.3f} ms")
    if args.json:
        with open(args.json, "w", encoding="utf-8") as out:
            json.dump({"depth": args.depth, "seed": seed, "connect_n": args.wins,
                       "positions": records}, out, indent=2)


def main():
    parser = argparse.ArgumentParser(description="Run parallel Connect-4 CPU vs CPU benchmarks.")
    parser.add_argument("-n", "--games", type=int, default=20, help="Number of games to simulate (default: 20)")
    parser.add_argument("-w", "--workers", type=int, default=os.cpu_count() or 1, help="Parallel worker processes (default: CPU count)")
    parser.add_argument("-d", "--depth", type=int, default=3, help="Agent search depth (default: 3)")
    parser.add_argument("--rows", type=int, default=6, help="Board rows (default: 6)")
    parser.add_argument("--cols", type=int, default=7, help="Board columns (default: 7)")
    parser.add_argument("--wins", type=int, default=4, help="Connected discs needed to win (default: 4)")
    parser.add_argument("--max-plies", type=int, default=200, help="Max plies before calling a draw (default: 200)")
    parser.add_argument("--p1-level", type=int, choices=[1, 2, 3, 4, 5], default=1, help="Player 1 level: 1=Random, 2=Expectiminimax, 3=Minimax, 4=Expectiminimax v2, 5=Expectiminimax vs deterministic minimax (default: 1)")
    parser.add_argument("--p2-level", type=int, choices=[1, 2, 3, 4, 5], default=2, help="Player 2 level: 1=Random, 2=Expectiminimax, 3=Minimax, 4=Expectiminimax v2, 5=Expectiminimax vs deterministic minimax (default: 2)")
    parser.add_argument("--seed", type=int, default=None, help="Base random seed for reproducibility")
    parser.add_argument("--json", type=str, default=None, help="Optional path to write full JSON metrics")
    parser.add_argument("--positions", type=int, metavar="N",
                        help="Time both search agents serially on N shared positions instead of playing games")
    parser.add_argument("--compare-pruning", action="store_true",
                        help="Compare original and pruned expectiminimax in position timing mode")
    args = parser.parse_args()
    if args.compare_pruning and args.positions is None:
        parser.error("--compare-pruning requires --positions")

    if min(args.games, args.workers, args.depth, args.max_plies) < 1 or not 2 <= args.wins <= min(args.rows, args.cols):
        parser.error("Use positive run parameters and a connect length that fits both dimensions.")

    if args.positions is not None:
        if args.positions < 1:
            parser.error("--positions must be positive")
        time_positions(args)
        return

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
