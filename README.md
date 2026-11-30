# Connect-4
Connect 4 Group Project

Fully functional version of the game Connect-4, with a couple of twists:
- Players are able to customize their board size, as well as the amount of discs that need to be connected to win.
- There is a "pop-out" option. Instead of dropping in a piece, players may remove one of their own pieces currently on the bottom row of the game board, thus moving all the pieces above it down a level. 
- Choose to play against a friend, or against the computer!

## How to play

Simply run the code on Python 3! The IDE Spyder is recommended for this game. 

The game will be playable in the iPython console. The messages in the console will prompt you to enter certain integers that will give the game the commands it needs to understand your actions, like so:

![iPython console](https://i.gyazo.com/192171517e035e94dcf468f08eddb0ae.png)

The board is represented by a numpy array, with the numbers in the array corresponding to the player who placed that disc.

In the below example, notice how player 1 won by connecting 4 diagonal pieces!

![player 1 victory](https://i.gyazo.com/45d2f1ab497c285dd75a2491377eb564.png)

## CS571 agents and experiments

Install NumPy in your Python environment with `python -m pip install numpy`.
Run `python "Final Connect-4.py"` and choose CPU, then agent 3 to play
the deterministic alpha-beta baseline. Agent 2 is expectiminimax.
Both search three plies in interactive play and use the same bounded
heuristic. The baseline is inspired by Pekkala's alpha-beta approach.
It assumes intended placements during search. Both agents experience the
same stochastic drops during play. Blocked or off-board drift stays in the
intended column. Simultaneous wins are draws.

Reproduce the paired depth-two pilot with these commands:

```sh
python benchmark.py -n 10 -w 2 -d 2 --p1-level 3 --p2-level 2 --seed 571
python benchmark.py -n 10 -w 2 -d 2 --p1-level 2 --p2-level 3 --seed 571
```

Across both seat orders, minimax won 8 games, expectiminimax won 6,
and 6 were draws (including 2 games reaching the 200-ply limit).
These results describe a small, shallow-search experiment.

## Same-position timing

Run `python benchmark.py --positions 100 --depth 2 --seed 571 --json timing.json`
to time minimax and expectiminimax on the same 100 sampled positions and players
to move. The sampler takes 4–12 random legal actions between samples and starts
a new board after a terminal position. Samples can repeat. The benchmark runs
the searches sequentially, alternating which agent goes first. Only move
selection is timed. The JSON contains each board, player, intended move
(1-based column), and elapsed milliseconds. Reuse the seed to compare depths.

Board rules and transitions live in `game_engine.py`. Search and evaluation
live in `agents.py`. The interactive entry point remains `Final Connect-4.py`.

Use agent 4 for expectiminimax v2. It bounds the possible contribution of
sideways landings after evaluating the intended drop. To compare its timing
and move choices directly with the original on the same positions, run:

```sh
python benchmark.py --positions 10000 --depth 2 --seed 571 --compare-pruning --json timing-pruning-depth2-10000.json
```

Agent 5 predicts the opponent's intended action using agent 3's alpha-beta
minimax policy, including its tie-breaking and full configured depth at each
simulated opponent turn. Drops by either player still use the game's landing
probabilities. This gives agent 5 knowledge of its opponent and adds search
work beyond its own lookahead. To run 150 games in one seat order, use
`python benchmark.py -n 150 -d 3 --seed 571 --p1-level 5 --p2-level 3`.
Swap the level numbers for the other 150 games.
