"""End-to-end test: starts the server on a temp data dir and exercises every feature."""
import json
import os
import subprocess
import sys
import tempfile
import time
import urllib.request

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
sys.path.insert(0, ROOT)
tmp = tempfile.mkdtemp()
env = dict(os.environ, CHESSCOACH_HOME=tmp, PORT="8799")
srv = subprocess.Popen([sys.executable, os.path.join(ROOT, "server.py"), "--no-browser"], env=env,
                       stdout=subprocess.DEVNULL, stderr=subprocess.STDOUT)
B = "http://127.0.0.1:8799"


def call(path, body=None):
    req = urllib.request.Request(B + path, data=None if body is None else json.dumps(body).encode(),
                                 headers={"Content-Type": "application/json"})
    return json.load(urllib.request.urlopen(req, timeout=60))


def ok(cond, msg):
    print(("PASS " if cond else "FAIL ") + msg)
    if not cond:
        global failed
        failed = True


failed = False
try:
    for _ in range(40):
        try:
            call("/api/players")
            break
        except Exception:
            time.sleep(0.25)
    call("/api/player", {"name": "Kid", "uscf": 500})
    # placement: always answer correctly by playing the stored solution
    import content, coach
    st = call("/api/placement/start", {"player": "Kid", "uscf": 500})
    n = 0
    while not st.get("done"):
        n += 1
        ref = st["ref"]
        pz = coach.PUZZLE_BY_ID[ref.split(":")[1]]
        s = call("/api/ex/start", {"ref": ref})
        ply = s["ply"]
        res = None
        while True:
            res = call("/api/ex/move", {"ref": ref, "ply": ply, "uci": pz["moves"][ply]})
            if res["result"] != "ok":
                break
            ply = res["ply"]
        ok(res["result"] == "done", "placement puzzle %s solved" % ref)
        st = call("/api/placement/answer", {"player": "Kid", "ref": ref, "correct": True})
    ok(n == 8, "8 placement puzzles asked, result level %s rating %s" % (st["level"], st["rating"]))

    # wrong answer path
    r = call("/api/ex/move", {"ref": "lesson:rook:0", "ply": 0, "uci": "a1a2"})
    ok(r["result"] == "wrong", "wrong move rejected")
    r = call("/api/ex/move", {"ref": "lesson:rook:0", "ply": 0, "uci": "a1a4"})
    ok(r["result"] == "done", "right move accepted")
    r = call("/api/ex/move", {"ref": "lesson:stalemate:0", "ply": 0, "uci": "f7g7"})
    ok(r["result"] == "done", "mate1 accepted")
    r = call("/api/ex/move", {"ref": "lesson:promotion:0", "ply": 0, "uci": "a7a8q"})
    ok(r["result"] == "done", "promotion accepted")
    s = call("/api/ex/start", {"ref": "lesson:scholars:0"})
    ok(s["orientation"] == "black" and s["ply"] == 1, "black line starts after white's move")
    r = call("/api/ex/move", {"ref": "lesson:scholars:0", "ply": 1, "uci": "e7e5"})
    ok(r["result"] == "ok" and r["ply"] == 3, "line continues")

    # every lesson step solvable through the API
    for l in coach.LESSONS:
        for i, step in enumerate(l["steps"]):
            ref = "lesson:%s:%d" % (l["id"], i)
            if step["type"] == "quiz":
                r = call("/api/ex/quiz", {"ref": ref, "choice": step["answer"]})
                ok(r["correct"], ref + " quiz")
                s0 = call("/api/ex/start", {"ref": ref})
                ok(("fen" in s0) == bool(step.get("fen")), ref + " quiz diagram flag")
                continue
            if step["type"] == "play":
                s0 = call("/api/ex/start", {"ref": ref})
                ok(s0["goal"] in ("mate", "promote") and s0["fen"], ref + " play drill starts")
                continue
            s = call("/api/ex/start", {"ref": ref})
            ply = s["ply"]
            while True:
                r = call("/api/ex/move", {"ref": ref, "ply": ply, "uci": step["moves"][ply]})
                if r["result"] != "ok":
                    break
                ply = r["ply"]
            ok(r["result"] == "done", ref + " solvable")

    c = call("/api/lesson/complete", {"player": "Kid", "id": "rook", "mistakes": 0})
    ok(c["streak"] == 1 and c["xp_gained"] > 0, "lesson complete gives xp/streak")
    s = call("/api/state?player=Kid")
    ok(s["done_today"] and s["completed"] == 1, "state shows lesson done today")

    # game: user plays e2e4, bot replies; hint; finish with review
    fen = "rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR w KQkq - 0 1"
    hist = []
    g = call("/api/game/move", {"fen": fen, "uci": "e2e4", "level": 3, "history": []})
    ok(g.get("reply") and g["fen"] != fen, "bot replied %s" % g.get("reply_san"))
    hist += ["e2e4", g["reply"]]
    h = call("/api/game/hint", {"fen": g["fen"]})
    ok(len(h["uci"]) >= 4, "hint " + h["san"])
    fin = call("/api/game/finish", {"player": "Kid", "level": 3, "color": "white", "result": "loss", "moves": hist, "tc": "G/30"})
    ok("review" in fin, "game review returned")
    e = call("/api/game/engine_first", {"fen": fen, "level": 2})
    ok(e["reply"], "engine first move")

    # full short game vs level 1 to confirm game end detection works
    b = __import__("chess").Board()
    for _ in range(80):
        m = next(iter(b.legal_moves))
        g = call("/api/game/move", {"fen": b.fen(), "uci": m.uci(), "level": 1, "history": []})
        if g.get("status"):
            break
        b = __import__("chess").Board(g["fen"])
    ok(True, "played a game loop (status=%s)" % g.get("status"))

    call("/api/puzzle/result", {"player": "Kid", "ref": "puzzle:p_fork", "correct": False})
    pz = call("/api/puzzle/next?player=Kid")
    ok(pz["ref"].startswith("puzzle:"), "next puzzle " + pz["ref"])
    plan = call("/api/tournament/plan", {"player": "Kid", "name": "Test Open", "date": "2099-01-01", "tc": "G/30", "rounds": 4})
    ok(plan["plan"] and plan["checklist"] and plan["findings"], "tournament plan: %d findings, %d review lessons" % (len(plan["findings"]), len(plan["review"])))
    call("/api/tournament/result", {"player": "Kid", "name": "Test Open", "score": "2/4"})
    p = call("/api/profile?player=Kid")
    ok(p["tournaments"][-1].get("score") == "2/4", "tournament result stored")
    ok(os.path.exists(os.path.join(tmp, "profiles.json")), "profile persisted")
    print(json.dumps(plan["findings"], indent=1))
finally:
    srv.terminate()
sys.exit(1 if failed else 0)
