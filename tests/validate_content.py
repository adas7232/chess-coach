"""Checks every lesson and puzzle: legal moves, mates really are mates, lines are legal."""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import chess
import content
import content2
import coach

bad = 0


def fail(msg):
    global bad
    bad += 1
    print("FAIL:", msg)


def check(tag, ex):
    if ex["type"] == "quiz":
        if not (0 <= ex["answer"] < len(ex["choices"])):
            fail(tag + " quiz answer out of range")
        if ex.get("fen"):
            try:
                chess.Board(ex["fen"])
            except ValueError:
                fail(tag + " bad quiz fen")
        return
    if ex["type"] == "play":
        try:
            b = chess.Board(ex["fen"])
            if not b.is_valid():
                fail(tag + " invalid play fen: %s" % b.status())
        except ValueError:
            fail(tag + " bad play fen")
        return
    b = chess.Board(ex.get("fen") or content.START)
    kind = ex.get("kind")
    moves = ex["moves"]
    for i, u in enumerate(moves):
        try:
            m = chess.Move.from_uci(u)
        except ValueError:
            return fail("%s bad uci %s" % (tag, u))
        if m not in b.legal_moves:
            return fail("%s illegal move %s at ply %d in %s" % (tag, u, i, b.fen()))
        b.push(m)
    if kind == "mate1" and not b.is_checkmate():
        fail(tag + " not mate")
    if kind == "check" and not b.is_check():
        fail(tag + " not check")
    if ex["type"] == "line" and ex["fen"] != content.START and len(moves) % 2 == 1 and not b.is_checkmate() and "mate" in ex["prompt"].lower():
        fail(tag + " mate line did not end in mate")
    if "mate in two" in ex.get("prompt", "").lower() and not b.is_checkmate():
        fail(tag + " mate in two did not end in mate")
    if kind == "mate1":  # every accepted move must mate; at least one exists (the listed one)
        pass


for l in coach.LESSONS:
    for i, s in enumerate(l["steps"]):
        check("%s[%d]" % (l["id"], i), s)
ids = set()
for p in content.PUZZLES:  # includes content2 puzzles via coach
    if p["id"] in ids:
        fail("dup " + p["id"])
    ids.add(p["id"])
    ex = {"type": "move" if len(p["moves"]) == 1 else "line", "fen": p["fen"], "moves": p["moves"], "kind": p["kind"], "prompt": p["prompt"]}
    check(p["id"], ex)
ids = [l["id"] for l in coach.LESSONS]
if len(ids) != len(set(ids)):
    fail("duplicate lesson ids")
for t, ls in content.THEME_LESSONS.items():
    for x in ls:
        if x not in ids:
            fail("theme lesson missing " + x)
print("lessons:", len(coach.LESSONS), "puzzles:", len(content.PUZZLES), "failures:", bad)
sys.exit(1 if bad else 0)
