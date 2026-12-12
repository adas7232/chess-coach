"""Chess engine wrapper: Stockfish if installed, otherwise a small built-in engine."""
import os
import random
import shutil
import threading

import chess
import chess.engine

LEVELS = {
    1: dict(name="Baby Bot", elo=500, rand=0.55, depth=1),
    2: dict(name="Curious Cat", elo=700, rand=0.35, depth=1),
    3: dict(name="Friendly Fox", elo=900, rand=0.20, depth=2),
    4: dict(name="Clever Owl", elo=1100, rand=0.10, depth=3),
    5: dict(name="Knight Rider", elo=1320, rand=0.0, depth=4, uci_elo=1320),
    6: dict(name="Rook Runner", elo=1500, rand=0.0, depth=5, uci_elo=1500),
    7: dict(name="Bishop Boss", elo=1750, rand=0.0, depth=6, uci_elo=1750),
    8: dict(name="Grandmaster Bot", elo=2000, rand=0.0, depth=8, uci_elo=2000),
}

VAL = {chess.PAWN: 100, chess.KNIGHT: 320, chess.BISHOP: 330, chess.ROOK: 500, chess.QUEEN: 900, chess.KING: 0}
MATE = 10000


def find_stockfish():
    p = os.environ.get("STOCKFISH_PATH") or shutil.which("stockfish")
    for c in (p, "/usr/games/stockfish", "/usr/bin/stockfish", "/usr/local/bin/stockfish"):
        if c and os.path.exists(c):
            return c
    return None


# ---------- tiny fallback engine (material + centre, alpha-beta) ----------
def _eval(board):
    if board.is_checkmate():
        return -MATE
    if board.is_stalemate() or board.is_insufficient_material():
        return 0
    s = 0
    for sq, pc in board.piece_map().items():
        v = VAL[pc.piece_type]
        f, r = chess.square_file(sq), chess.square_rank(sq)
        v += int(8 - (abs(3.5 - f) + abs(3.5 - r)) * 2) if pc.piece_type != chess.KING else 0
        s += v if pc.color == board.turn else -v
    return s


def _search(board, depth, alpha, beta):
    if depth == 0 or board.is_game_over():
        return _eval(board)
    moves = sorted(board.legal_moves, key=lambda m: (board.is_capture(m), m.promotion is not None), reverse=True)
    best = -MATE * 2
    for m in moves:
        board.push(m)
        sc = -_search(board, depth - 1, -beta, -alpha)
        board.pop()
        if sc > best:
            best = sc
        alpha = max(alpha, sc)
        if alpha >= beta:
            break
    return best


def _fallback_best(board, depth):
    best, bm, scored = -MATE * 2, None, []
    for m in board.legal_moves:
        board.push(m)
        sc = -_search(board, depth - 1, -MATE * 2, MATE * 2)
        board.pop()
        scored.append((sc, m))
        if sc > best:
            best, bm = sc, m
    return bm, best


class Engine:
    def __init__(self):
        self.lock = threading.Lock()
        self.path = find_stockfish()
        self.sf = None
        if self.path:
            try:
                self.sf = chess.engine.SimpleEngine.popen_uci(self.path)
            except Exception:
                self.sf = None

    @property
    def name(self):
        return "Stockfish" if self.sf else "Built-in simple engine (install stockfish for stronger play)"

    def best_move(self, board, level):
        cfg = LEVELS[level]
        legal = list(board.legal_moves)
        if not legal:
            return None
        # Occasional human-like slip for the lower levels, but always take a mate in one.
        if cfg["rand"] and random.random() < cfg["rand"]:
            for m in legal:
                board.push(m)
                mate = board.is_checkmate()
                board.pop()
                if mate:
                    return m
            return random.choice(legal)
        if self.sf:
            with self.lock:
                try:
                    if "uci_elo" in cfg:
                        self.sf.configure({"UCI_LimitStrength": True, "UCI_Elo": cfg["uci_elo"]})
                        limit = chess.engine.Limit(time=0.3)
                    else:
                        self.sf.configure({"UCI_LimitStrength": False, "Skill Level": 0})
                        limit = chess.engine.Limit(depth=cfg["depth"])
                    return self.sf.play(board, limit).move
                except Exception:
                    pass
        with self.lock:
            return _fallback_best(board, min(cfg["depth"], 3))[0]

    def evaluate(self, board, depth=8):
        """Centipawn score from the side-to-move's view, plus best move."""
        with self.lock:
            if self.sf:
                try:
                    info = self.sf.analyse(board, chess.engine.Limit(depth=depth, time=0.4))
                    sc = info["score"].pov(board.turn).score(mate_score=MATE)
                    pv = info.get("pv")
                    return sc, (pv[0] if pv else None)
                except Exception:
                    pass
            m, sc = _fallback_best(board, 2)
            return sc, m

    def hint(self, board):
        return self.evaluate(board, depth=10)[1]

    def close(self):
        if self.sf:
            try:
                self.sf.quit()
            except Exception:
                pass
