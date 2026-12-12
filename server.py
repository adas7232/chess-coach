#!/usr/bin/env python3
"""Chess Coach: local web server. Run: python3 server.py  (opens http://127.0.0.1:8800)"""
import json
import mimetypes
import os
import sys
import threading
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlparse, parse_qs

import chess

import coach
import content
from engine import Engine, LEVELS

ROOT = os.path.dirname(os.path.abspath(__file__))
STATIC = os.path.join(ROOT, "static")
ENGINE = Engine()


# ---------------------------------------------------------------- exercises
def get_ex(ref):
    kind, _, rest = ref.partition(":")
    if kind == "puzzle":
        z = coach.PUZZLE_BY_ID[rest]
        ex = {"type": "move" if len(z["moves"]) == 1 else "line", "prompt": z["prompt"], "fen": z["fen"],
              "moves": z["moves"], "hint": "", "explain": "", "user": "w"}
        if z["kind"]:
            ex["kind"] = z["kind"]
        return ex
    lid, idx = rest.rsplit(":", 1)
    return coach.LESSON_BY_ID[lid]["steps"][int(idx)]


def _board(ex, ply):
    b = chess.Board(ex.get("fen") or content.START)
    for u in ex["moves"][:ply]:
        b.push_uci(u)
    return b


def ex_start(ref):
    ex = get_ex(ref)
    if ex["type"] == "quiz":
        out = {"type": "quiz", "prompt": ex["prompt"], "choices": ex["choices"]}
        if ex.get("fen"):
            out["fen"] = ex["fen"]
            out["orientation"] = ex.get("orientation", "white")
        return out
    if ex["type"] == "play":
        b = chess.Board(ex["fen"])
        return {"type": "play", "prompt": ex["prompt"], "fen": ex["fen"], "goal": ex["goal"],
                "level": ex.get("level", 8), "max_moves": ex.get("max_moves", 40),
                "orientation": "white" if b.turn == chess.WHITE else "black", "hint": ex.get("hint", ""),
                "explain": ex.get("explain", "")}
    ply = 0
    if ex["type"] == "line" and ex.get("user") == "b":
        ply = 1
    b = _board(ex, ply)
    return {"type": ex["type"], "prompt": ex["prompt"], "fen": b.fen(), "ply": ply,
            "orientation": "black" if ex.get("user") == "b" or (ex.get("fen") and b.turn == chess.BLACK) else "white",
            "last": ex["moves"][0] if ply else None, "hint": ex.get("hint", "")}


def ex_move(ref, ply, uci):
    ex = get_ex(ref)
    b = _board(ex, ply)
    try:
        mv = chess.Move.from_uci(uci)
    except ValueError:
        return {"result": "wrong"}
    if mv not in b.legal_moves:
        return {"result": "wrong"}
    expected = ex["moves"][ply]
    kind = ex.get("kind")
    em = chess.Move.from_uci(expected)
    if ex["type"] == "move" and kind == "mate1":
        b.push(mv)
        ok = b.is_checkmate()
        b.pop()
    elif ex["type"] == "move" and kind == "check":
        ok = b.gives_check(mv)
    elif ex["type"] == "move" and ex.get("accept_to"):
        ok = chess.square_name(mv.to_square) in ex["accept_to"]
    else:
        ok = uci == expected or uci in ex.get("ok", []) or (
            mv.from_square == em.from_square and mv.to_square == em.to_square and mv.promotion)
    if not ok:
        return {"result": "wrong"}
    b.push(mv)
    notes = ex.get("notes", {})
    note = notes.get(str(ply), "")
    nxt = ply + 1
    if ex["type"] == "move" or kind or nxt >= len(ex["moves"]):
        return {"result": "done", "fen": b.fen(), "explain": ex.get("explain", ""), "note": note}
    reply = ex["moves"][nxt]
    b.push_uci(reply)
    rnote = notes.get(str(nxt), "")
    nxt += 1
    note = (note + " " + rnote).strip()
    if nxt >= len(ex["moves"]):
        return {"result": "done", "fen": b.fen(), "reply": reply, "explain": ex.get("explain", ""), "note": note}
    return {"result": "ok", "fen": b.fen(), "reply": reply, "ply": nxt, "note": note}


def board_info(fen):
    b = chess.Board(fen)
    status = None
    if b.is_checkmate():
        status = "checkmate"
    elif b.is_stalemate():
        status = "stalemate"
    elif b.is_insufficient_material():
        status = "insufficient"
    elif b.can_claim_threefold_repetition() or b.is_fifty_moves():
        status = "draw"
    return {"moves": [m.uci() for m in b.legal_moves], "turn": "white" if b.turn else "black",
            "check": b.is_check(), "status": status}


# ---------------------------------------------------------------- game
def game_move(fen, uci, level, history):
    b = chess.Board(fen)
    mv = chess.Move.from_uci(uci)
    if mv not in b.legal_moves:
        return {"error": "illegal"}
    san = b.san(mv)
    b.push(mv)
    out = {"san": san, "fen": b.fen(), "fen_user": b.fen(), "reply": None, "reply_san": None, "status": None, "winner": None}
    if _over(b, out, mover_won=True):
        return out
    em = ENGINE.best_move(b, level)
    out["reply"] = em.uci()
    out["reply_san"] = b.san(em)
    b.push(em)
    out["fen"] = b.fen()
    _over(b, out, mover_won=False)
    out["check"] = b.is_check()
    return out


def _over(b, out, mover_won):
    if b.is_checkmate():
        out["status"], out["winner"] = "checkmate", "user" if mover_won else "bot"
    elif b.is_stalemate():
        out["status"] = "stalemate"
    elif b.is_insufficient_material():
        out["status"] = "insufficient"
    elif b.is_seventyfive_moves() or b.is_fivefold_repetition():
        out["status"] = "draw"
    return out["status"] is not None


# ---------------------------------------------------------------- HTTP
class H(BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def _json(self, obj, code=200):
        data = json.dumps(obj).encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Cache-Control", "no-store")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        u = urlparse(self.path)
        q = {k: v[0] for k, v in parse_qs(u.query).items()}
        try:
            if u.path.startswith("/api/"):
                return self._json(self.api_get(u.path, q))
        except Exception as e:  # keep the app alive
            return self._json({"error": str(e)}, 500)
        p = "index.html" if u.path in ("/", "") else u.path.lstrip("/")
        fp = os.path.normpath(os.path.join(STATIC, p))
        if not fp.startswith(STATIC) or not os.path.isfile(fp):
            self.send_response(404)
            self.end_headers()
            return
        data = open(fp, "rb").read()
        self.send_response(200)
        self.send_header("Content-Type", mimetypes.guess_type(fp)[0] or "application/octet-stream")
        self.send_header("Cache-Control", "no-store")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_POST(self):
        n = int(self.headers.get("Content-Length") or 0)
        body = json.loads(self.rfile.read(n) or b"{}")
        try:
            return self._json(self.api_post(urlparse(self.path).path, body))
        except Exception as e:
            return self._json({"error": str(e)}, 500)

    def api_get(self, path, q):
        if path == "/api/players":
            return {"players": coach.list_players(), "engine": ENGINE.name}
        if path == "/api/state":
            return coach.state(q["player"]) or {"error": "no such player"}
        if path == "/api/lessons":
            p = coach.get_player(q["player"])
            return {"lessons": [dict(coach.lesson_summary(l), done=l["id"] in p["completed"]) for l in coach.LESSONS]}
        if path == "/api/lesson":
            l = coach.LESSON_BY_ID[q["id"]]
            return {"id": l["id"], "title": l["title"], "icon": l["icon"], "intro": l["intro"], "steps": len(l["steps"])}
        if path == "/api/levels":
            return {"levels": {k: {"name": v["name"], "elo": v["elo"]} for k, v in LEVELS.items()}}
        if path == "/api/puzzle/next":
            return {"ref": "puzzle:" + coach.next_puzzle(q["player"])}
        if path == "/api/profile":
            return coach.get_player(q["player"])
        return {"error": "not found"}

    def api_post(self, path, b):
        if path == "/api/player":
            return coach.create_player(b["name"].strip(), b.get("uscf"), b.get("age"))
        if path == "/api/legal":
            return board_info(b["fen"])
        if path == "/api/ex/start":
            return ex_start(b["ref"])
        if path == "/api/ex/move":
            return ex_move(b["ref"], int(b["ply"]), b["uci"])
        if path == "/api/level":
            coach.update_player(b["player"], lambda p: p.update(start_level=int(b["level"])))
            return {"ok": True}
        if path == "/api/ex/quiz":
            ex = get_ex(b["ref"])
            return {"correct": int(b["choice"]) == ex["answer"], "explain": ex.get("explain", "")}
        if path == "/api/lesson/complete":
            return coach.complete_lesson(b["player"], b["id"], int(b.get("mistakes", 0)))
        if path == "/api/placement/start":
            return coach.placement_start(b["player"], b.get("uscf"))
        if path == "/api/placement/answer":
            return coach.placement_answer(b["player"], b["ref"], bool(b["correct"]))
        if path == "/api/puzzle/result":
            coach.puzzle_result(b["player"], b["ref"].split(":")[1], bool(b["correct"]))
            return {"ok": True}
        if path == "/api/game/move":
            return game_move(b["fen"], b["uci"], int(b["level"]), b.get("history", []))
        if path == "/api/game/engine_first":
            bd = chess.Board(b["fen"])
            m = ENGINE.best_move(bd, int(b["level"]))
            san = bd.san(m)
            bd.push(m)
            return {"reply": m.uci(), "reply_san": san, "fen": bd.fen()}
        if path == "/api/game/hint":
            bd = chess.Board(b["fen"])
            m = ENGINE.hint(bd)
            return {"uci": m.uci(), "san": bd.san(m)}
        if path == "/api/game/finish":
            color = chess.WHITE if b["color"] == "white" else chess.BLACK
            review = coach.review_game(ENGINE, b["moves"], color)
            r = coach.finish_game(b["player"], int(b["level"]), b["color"], b["result"], b["moves"], b.get("tc", ""), review)
            return {"review": review, "rating": r["rating"]}
        if path == "/api/tournament/plan":
            return coach.tournament_plan(b["player"], b.get("name", "Tournament"), b.get("date", ""), b.get("tc", "G/30"), b.get("rounds", 4))
        if path == "/api/tournament/result":
            def f(p):
                for t in reversed(p["tournaments"]):
                    if t["name"] == b["name"]:
                        t["score"] = b["score"]
                        t["notes"] = b.get("notes", "")
                        break
            coach.update_player(b["player"], f)
            return {"ok": True}
        return {"error": "not found"}


def _running_url():
    """If this user already has a Chess Coach running, return its URL (so we reuse it)."""
    import urllib.request
    try:
        with open(PIDFILE) as f:
            port = int(f.read().strip())
        r = urllib.request.urlopen("http://127.0.0.1:%d/api/players" % port, timeout=2)
        if b"engine" in r.read():
            return "http://127.0.0.1:%d" % port
    except Exception:
        pass
    return None


PIDFILE = os.path.join(coach.HOME, "port.txt")


def main():
    # Chess Coach uses ports 8800+ only. 8765 belongs to mBot Studio: never touch it.
    start = int(os.environ.get("PORT", "8800"))
    os.makedirs(coach.HOME, exist_ok=True)
    existing = _running_url()
    if existing and "--no-browser" not in sys.argv:
        webbrowser.open(existing)
        return
    srv = None
    for port in range(start, start + 30):
        try:
            srv = ThreadingHTTPServer(("127.0.0.1", port), H)
            break
        except OSError:
            continue
    if srv is None:
        sys.exit("No free port found")
    with open(PIDFILE, "w") as f:
        f.write(str(port))
    url = "http://127.0.0.1:%d" % port
    print("Chess Coach running at", url, "| engine:", ENGINE.name, "| data:", coach.HOME)
    if "--no-browser" not in sys.argv:
        threading.Timer(0.8, lambda: webbrowser.open(url)).start()
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        ENGINE.close()


if __name__ == "__main__":
    main()
