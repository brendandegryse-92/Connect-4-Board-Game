"""Connect-N PopOut board state, rules, and transitions."""

import random
from functools import lru_cache

import numpy as np

class Game:
    turn = 0 #this determines whether it is player 1 or CPU/player 2 playing
    wins = 0 #this represents the number of connected discs required to win
    game_over = False #initialise game
    rows = 0 # this represents the number of rows of the board
    cols = 0 # this represents the number of columns of the board
    mat = None # this represents the board matrix


@lru_cache(maxsize=32)
def windows(rows, cols, length):
    """Flat cell indices for each horizontal, vertical and diagonal window."""
    lines = []
    for dr, dc in ((0, 1), (1, 0), (1, 1), (1, -1)):
        for r in range(rows):
            for c in range(cols):
                end_r, end_c = r + (length-1)*dr, c + (length-1)*dc
                if 0 <= end_r < rows and 0 <= end_c < cols:
                    lines.append([(r+i*dr)*cols + c+i*dc for i in range(length)])
    return np.asarray(lines, dtype=int).reshape(-1, length)


def check_victory(game, next_turn=None):
    """Return 0 for ongoing, 1/2 for a winner, or 3 for a draw.
    
    Live callers check immediately after moving. Search states already
    point to the next player and pass that turn explicitly.
    """
    cells = game.mat.ravel()[windows(game.rows, game.cols, game.wins)]
    winners = np.unique(cells[(cells[:, 0] != 0) & (cells == cells[:, :1]).all(axis=1), 0])
    if len(winners) == 2:
        return 3
    if len(winners):
        return int(winners[0])
    if next_turn is None:
        next_turn = 1 - game.turn
    if not np.any(game.mat[0] == 0) and not np.any(game.mat[-1] == next_turn + 1):
        return 3
    return 0


def apply_move(game, col, pop):
    if not check_move(game, col, pop):
        raise ValueError("Illegal move")
    if not pop:
        columns, weights = zip(*get_drop_outcomes(game, col))
        col = random.choices(columns, weights=weights)[0]
    game.mat[:] = simulate_move(game, col, pop).mat
    return game.mat


def check_move(game, col, pop):
    if not 0 <= col < game.cols:
        return False
    return game.mat[-1, col] == game.turn + 1 if pop else game.mat[0, col] == 0


def clone_game(game):
    '''Returns a lightweight copy of the game state for tree search.'''
    copy_game = Game()
    copy_game.turn = game.turn
    copy_game.wins = game.wins
    copy_game.game_over = game.game_over
    copy_game.rows = game.rows
    copy_game.cols = game.cols
    copy_game.mat = game.mat.copy()
    return copy_game


def get_valid_moves(game):
    '''Returns all legal (col, pop) moves ordered from center column outward.'''
    center = (game.cols - 1) / 2.0
    col_order = sorted(range(game.cols), key=lambda c: abs(c - center))
    moves = []
    for col in col_order:
        if check_move(game, col, False):
            moves.append((col, False))
    for col in col_order:
        if check_move(game, col, True):
            moves.append((col, True))
    return moves


def get_drop_outcomes(game, col):
    '''Returns [(actual_col, probability), ...] matching the stochastic drop model in apply_move.'''
    neighbors = [c for c in (col-1, col+1) if check_move(game, c, False)]
    return [(col, 1 - 0.1 * len(neighbors))] + [(c, 0.1) for c in neighbors]


def simulate_move(game, actual_col, pop):
    '''Deterministically applies a drop into actual_col or a pop from actual_col on a cloned game.'''
    next_game = clone_game(game)
    if not pop:
        for r in range(next_game.rows - 1, -1, -1):
            if next_game.mat[r][actual_col] == 0:
                next_game.mat[r][actual_col] = next_game.turn + 1
                break
    else:
        specific_column = next_game.mat[:, actual_col]
        popped_out = np.roll(specific_column, 1)
        popped_out[0] = 0
        next_game.mat[:, actual_col] = popped_out
    next_game.turn = (next_game.turn + 1) % 2
    return next_game
