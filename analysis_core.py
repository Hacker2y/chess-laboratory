"""Stockfish-backed PGN analysis. Scores are from the moving side's perspective."""
from __future__ import annotations
import io, math, os
from collections import Counter
from typing import Any
import chess
import chess.engine
import chess.pgn

MAX_PGN_CHARS = 25_000
MAX_PLIES = 160
MAX_DEPTH = 20

class AnalysisError(ValueError):
    pass

def _score_text(score: chess.engine.Score) -> str:
    mate = score.mate()
    if mate is not None:
        return f"Mate in {mate}" if mate > 0 else f"Mated in {abs(mate)}"
    return f"{score.score() / 100:+.2f}"

def _score_cp(score: chess.engine.Score) -> int:
    return int(score.score(mate_score=100_000))

def _classification(loss: int) -> str:
    if loss <= 10: return "Excellent"
    if loss <= 30: return "Good"
    if loss <= 100: return "Inaccuracy"
    if loss <= 200: return "Mistake"
    return "Blunder"

def analyze_pgn(pgn_text: str, depth: int = 15, stockfish_path: str | None = None) -> dict[str, Any]:
    if not isinstance(pgn_text, str) or not pgn_text.strip():
        raise AnalysisError("Please provide a PGN game.")
    if len(pgn_text) > MAX_PGN_CHARS:
        raise AnalysisError(f"PGN is too large. Maximum size is {MAX_PGN_CHARS} characters.")
    if not isinstance(depth, int) or isinstance(depth, bool) or not 8 <= depth <= MAX_DEPTH:
        raise AnalysisError(f"Depth must be an integer from 8 to {MAX_DEPTH}.")
    game = chess.pgn.read_game(io.StringIO(pgn_text))
    if game is None:
        raise AnalysisError("I could not read a game from that PGN. Check that the moves are included.")
    if game.errors:
        raise AnalysisError("The PGN contains invalid notation: " + "; ".join(str(e) for e in game.errors[:3]))
    moves = list(game.mainline_moves())
    if not moves:
        raise AnalysisError("The PGN contains no moves.")
    if len(moves) > MAX_PLIES:
        raise AnalysisError(f"This game has {len(moves)} plies. The current limit is {MAX_PLIES}.")
    path = stockfish_path or os.getenv("STOCKFISH_PATH", "/usr/local/bin/stockfish")
    if not os.path.isfile(path):
        raise RuntimeError("Stockfish binary was not found on the server.")
    board = game.board()
    if not board.is_valid():
        raise AnalysisError("The PGN starts from an invalid chess position.")
    engine = None
    rows = []
    losses_by_side = {"White": [], "Black": []}
    counts = Counter()
    try:
        engine = chess.engine.SimpleEngine.popen_uci(path, timeout=30)
        engine.configure({"Threads": 2, "Hash": 64})
        limit = chess.engine.Limit(depth=depth)
        info = engine.analyse(board, limit)
        for index, move in enumerate(moves):
            mover = "White" if board.turn == chess.WHITE else "Black"
            best_move = info.get("pv", [None])[0]
            if best_move is None:
                raise RuntimeError("Stockfish did not return a best move.")
            best_san = board.san(best_move)
            played_san = board.san(move)
            before_score = info["score"].pov(board.turn)
            best_cp = _score_cp(before_score)
            before_text = _score_text(before_score)
            board.push(move)
            after_info = engine.analyse(board, limit)
            after_score = after_info["score"].pov(not board.turn)
            played_cp = _score_cp(after_score)
            after_text = _score_text(after_score)
            loss = max(0, best_cp - played_cp)
            label = _classification(loss)
            counts[label] += 1
            losses_by_side[mover].append(loss)
            rows.append({
                "move_number": index // 2 + 1, "ply": index + 1, "side": mover,
                "played": played_san, "best_move": best_san,
                "evaluation_before": before_text, "evaluation_after": after_text,
                "centipawn_loss": loss, "classification": label,
            })
            info = after_info
    finally:
        if engine is not None:
            engine.quit()
    all_losses = [r["centipawn_loss"] for r in rows]
    mean_loss = sum(all_losses) / len(all_losses)
    estimated_accuracy = round(100 * math.exp(-mean_loss / 180), 1)
    return {
        "engine": "Stockfish 19", "depth": depth,
        "headers": {key: game.headers.get(key, "") for key in ("White", "Black", "Result", "Event", "Date", "Opening")},
        "summary": {
            "plies_analyzed": len(rows), "average_centipawn_loss": round(mean_loss, 1),
            "estimated_accuracy": estimated_accuracy,
            "accuracy_note": "Custom estimate based on average centipawn loss; not an official Chess.com or Lichess accuracy score.",
            "classifications": dict(counts),
            "white_average_loss": round(sum(losses_by_side["White"]) / len(losses_by_side["White"]), 1) if losses_by_side["White"] else None,
            "black_average_loss": round(sum(losses_by_side["Black"]) / len(losses_by_side["Black"]), 1) if losses_by_side["Black"] else None,
        },
        "moves": rows,
    }
