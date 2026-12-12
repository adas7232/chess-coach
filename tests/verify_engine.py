"""Uses Stockfish to sanity-check lesson positions. Run on the Mint PC: python3 tests/verify_engine.py"""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import chess, chess.engine
import coach, content
from engine import find_stockfish

path = find_stockfish()
if not path:
    sys.exit("Stockfish not installed")
sf = chess.engine.SimpleEngine.popen_uci(path)
LIM = chess.engine.Limit(depth=18)
bad = 0

def score(b):
    return sf.analyse(b, LIM)["score"].pov(chess.WHITE).score(mate_score=10000)

def warn(m):
    global bad
    bad += 1
    print("CHECK:", m)

for l in coach.LESSONS:
    for i, s in enumerate(l["steps"]):
        tag = "%s[%d]" % (l["id"], i)
        if s["type"] == "play":
            b = chess.Board(s["fen"])
            sc = score(b)
            side = 1 if b.turn == chess.WHITE else -1
            print("play", tag, "eval", sc)
            if side * sc < 250:
                warn(tag + " drill does not look winning (eval %d)" % sc)
        elif s["type"] == "move" and not s.get("kind"):
            b = chess.Board(s["fen"])
            best = sf.analyse(b, LIM)["pv"][0]
            played = chess.Move.from_uci(s["moves"][0])
            pb = b.copy(); pb.push(played)
            side = 1 if b.turn == chess.WHITE else -1
            diff = side * (score(b) - score(pb))
            if best != played and diff > 60:
                warn("%s expected %s but engine prefers %s (loses %d)" % (tag, played, best, diff))
for p in content.PUZZLES:
    if p["kind"] or len(p["moves"]) != 1:
        continue
    b = chess.Board(p["fen"]); played = chess.Move.from_uci(p["moves"][0]); best = sf.analyse(b, LIM)["pv"][0]
    pb = b.copy(); pb.push(played)
    side = 1 if b.turn == chess.WHITE else -1
    diff = side * (score(b) - score(pb))
    if best != played and diff > 60:
        warn("puzzle %s expected %s, engine prefers %s (loses %d)" % (p["id"], played, best, diff))
sf.quit()
print("engine checks flagged:", bad)
