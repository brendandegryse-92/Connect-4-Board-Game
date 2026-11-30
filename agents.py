"""Random, minimax and expectiminimax players."""

import random

import numpy as np

from game_engine import check_victory, get_drop_outcomes, get_valid_moves, simulate_move, windows


def evaluate_board(game, cpu_player=2, depth=0):
    winner = check_victory(game, game.turn)
    if winner:
        if winner == 3:
            return 0
        return 10000 if winner == cpu_player else -10000
    indices = windows(game.rows, game.cols, game.wins)
    cells = game.mat.ravel()[indices]
    own = (cells == cpu_player).sum(axis=1)
    other = (cells == 3-cpu_player).sum(axis=1)
    playable = game.mat == 0
    playable[:-1] &= game.mat[1:] != 0
    reachable = playable.ravel()[indices].any(axis=1)
    n = game.wins
    score = 5 * np.count_nonzero(game.mat[:, (game.cols-1)//2] == cpu_player)
    score += 1000 * np.count_nonzero((own == n-1) & (other == 0) & reachable)
    score -= 1200 * np.count_nonzero((other == n-1) & (own == 0) & reachable)
    if n > 2:
        score += 10 * np.count_nonzero((own == n-2) & (other == 0))
        score -= 12 * np.count_nonzero((other == n-2) & (own == 0))
    return max(-9000, min(9000, score))


def minimax(game, depth, cpu_player, alpha=float("-inf"), beta=float("inf")):
    """Search intended placements and deterministic pops with alpha-beta pruning."""
    if depth <= 0 or check_victory(game, game.turn):
        return None, evaluate_board(game, cpu_player)
    maximizing = game.turn + 1 == cpu_player
    best = float("-inf") if maximizing else float("inf")
    best_move = None
    for move in get_valid_moves(game):
        child = simulate_move(game, *move)
        _, value = minimax(child, depth-1, cpu_player, alpha, beta)
        if (maximizing and value > best) or (not maximizing and value < best):
            best, best_move = value, move
        if maximizing:
            alpha = max(alpha, best)
        else:
            beta = min(beta, best)
        if alpha >= beta:
            break
    return best_move, best


def expectiminimax(game, depth=3, my_turn=True, cpu_player=2, memo=None):
    return _expectiminimax(game, depth, my_turn, cpu_player, memo, prune=False)


def expectiminimax_v2(game, depth=3, my_turn=True, cpu_player=2, memo=None):
    """Expectiminimax with exact chance-outcome bounds at each decision node."""
    return _expectiminimax(game, depth, my_turn, cpu_player, memo, prune=True)


def expectiminimax_vs_minimax(game, depth=3):
    """Predict the actual opponent policy at its full configured search depth."""
    return _expectiminimax(game, depth, True, game.turn + 1, {}, False, depth)


def _predict_minimax_move(game, depth):
    return minimax(game, depth, game.turn + 1)[0]


def _expectiminimax(game, depth, my_turn, cpu_player, memo, prune, opponent_depth=None):
    '''Expectiminimax search over MAX (CPU), MIN (opponent), and CHANCE (stochastic drop) nodes.

    Returns:
        ((col, pop) | None, float): Best move and its expected utility.
    '''
    if memo is None:
        memo = {}

    winner = check_victory(game, game.turn)
    if winner != 0 or depth <= 0:
        return None, evaluate_board(game, cpu_player, depth)

    if opponent_depth is not None and not my_turn:
        moves = [_predict_minimax_move(game, opponent_depth)]
    else:
        moves = get_valid_moves(game)
    if not moves:
        return None, evaluate_board(game, cpu_player, depth)

    def eval_outcome(actual_col, pop):
        next_game = simulate_move(game, actual_col, pop)
        key = (next_game.mat.tobytes(), next_game.turn, depth - 1)
        if key in memo:
            return memo[key]
        if check_victory(next_game, next_game.turn) != 0 or depth - 1 <= 0:
            val = evaluate_board(next_game, cpu_player, depth - 1)
        else:
            _, val = _expectiminimax(next_game, depth - 1, not my_turn, cpu_player, memo, prune, opponent_depth)
        memo[key] = val
        return val

    best_move = None
    best_val = float("-inf") if my_turn else float("inf")

    for col, pop in moves:
        if not pop:
            # Chance node: expected value over stochastic drop outcomes (0.1 left, 0.8 center, 0.1 right)
            outcomes = get_drop_outcomes(game, col)
            if prune and best_move is not None and len(outcomes) > 1:
                # The engine lists the intended (most likely) landing first.
                actual_col, prob = outcomes[0]
                first = prob * eval_outcome(actual_col, False)
                # All utilities lie in [-10000, 10000]. Allow headroom for
                # floating-point rounding before discarding the other outcomes.
                remaining_bound = (1 - prob) * 10000 + 1e-9
                if my_turn and first + remaining_bound < best_val:
                    continue
                if not my_turn and first - remaining_bound > best_val:
                    continue
                terms = [first]
                terms.extend(p * eval_outcome(c, False) for c, p in outcomes[1:])
                expected_val = sum(terms)
            else:
                expected_val = sum(prob * eval_outcome(actual_col, False) for actual_col, prob in outcomes)
        else:
            # Pop-out is deterministic
            expected_val = eval_outcome(col, True)

        if my_turn:
            if expected_val > best_val or best_move is None:
                best_val = expected_val
                best_move = (col, pop)
        else:
            if expected_val < best_val or best_move is None:
                best_val = expected_val
                best_move = (col, pop)

    return best_move, best_val


def computer_move(game, level=1, depth=3):
    if level == 1:
        while True:
            move = random.randint(0, game.cols) 
            if move == game.cols:
                pop = True 
                specific_row = game.mat[game.rows-1,:] # bottom row of board is isolated
                searchval = game.turn + 1 
                eligible_columns = np.where(specific_row == searchval)[0] # indexes are acquired where the CPU's pieces are at the bottom row.
                try:
                    col = random.choice(eligible_columns) # CPU makes random choice from one of these valid columns
                    return col, pop
                except (IndexError):
                    continue
            else: 
                pop = False
                col = move
                return col, pop
    elif level == 5:
        return expectiminimax_vs_minimax(game, depth)[0]
    elif level == 4:
        return expectiminimax_v2(game, depth, True, game.turn + 1)[0]
    elif level == 3:
        return minimax(game, depth, game.turn + 1)[0]
    elif level == 2:
        best_move, _ = expectiminimax(game, depth=depth, my_turn=True, cpu_player=game.turn + 1)
        if best_move is not None:
            return best_move
        return computer_move(game, level=1)

# - Function receives 1) my_game.mat and, 2) level of CPU as input.
# - Since my_game.mat is defined as my_game.mat = np.zeros((my_game.rows, my_game.cols)),
# the function can acquire the column count right from the inputted my_game.mat.
# - Since level = 1, a random integer roll between 0 and column count then takes place.
# - Integer rolls between 0 and my_game.cols-1 correspond to piece positions to drop on the board.
# - An Integer roll of my_game.cols returns True pop value, and the function then attempts to look
# for valid columns to pop-out from. Then it makes a random choice from one of those columns.
# - As a result, the bigger the board, the more it chooses to drop a piece rather than pop out.
# - This is our way to avoid the issue of the CPU using pop-out excessively.
# - If the CPU first rolls a pop = True but has no valid pieces to pop out, the code uses
#  a "while True" loop to keep forcing a re-roll until it chooses to drop a piece instead.
# - In either event, both a col and boolean pop value are returned, which determine the CPU's
# move.
