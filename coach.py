"""Player profiles, placement test, daily lessons, game review and tournament planning."""
import datetime as dt
import json
import os
import threading

import chess

import content
import content2
from engine import LEVELS, MATE

HOME = os.environ.get("CHESSCOACH_HOME") or os.path.join(os.path.expanduser("~"), ".chesscoach")
os.makedirs(HOME, exist_ok=True)
DB = os.path.join(HOME, "profiles.json")
_lock = threading.Lock()

LESSONS = list(content.LESSONS) + list(content2.LESSONS2)
content.PUZZLES.extend(content2.PUZZLES2)
_custom = os.path.join(HOME, "custom_lessons.json")
if os.path.exists(_custom):
    try:
        LESSONS += json.load(open(_custom, encoding="utf-8"))
    except Exception:
        pass
LESSON_BY_ID = {l["id"]: l for l in LESSONS}
PUZZLE_BY_ID = {p["id"]: p for p in content.PUZZLES}


def today():
    return dt.date.today().isoformat()


def _load():
    try:
        return json.load(open(DB, encoding="utf-8"))
    except Exception:
        return {"players": {}}


def _save(d):
    tmp = DB + ".tmp"
    json.dump(d, open(tmp, "w", encoding="utf-8"), indent=1)
    os.replace(tmp, DB)


def get_player(name):
    with _lock:
        return _load()["players"].get(name)


def update_player(name, fn):
    with _lock:
        d = _load()
        p = d["players"].get(name)
        if p is None:
            return None
        r = fn(p)
        _save(d)
        return r if r is not None else p


def list_players():
    return sorted(_load()["players"].keys())


def create_player(name, uscf=None, age=None):
    with _lock:
        d = _load()
        if name not in d["players"]:
            d["players"][name] = {
                "name": name, "uscf": uscf, "age": age, "rating": 600.0, "placed": False, "start_level": 1,
                "xp": 0, "streak": 0, "best_streak": 0, "last_lesson_date": None, "completed": [],
                "lesson_log": [], "themes": {}, "games": [], "tournaments": [], "puzzles_solved": 0,
                "created": today(),
            }
            _save(d)
        return d["players"][name]


# ------------------------------------------------------------------ placement
PLACE_N = 8
_place = {}


def _expected(r, opp):
    return 1 / (1 + 10 ** ((opp - r) / 400))


def placement_start(name, uscf=None):
    est = 700.0
    if uscf:
        est = max(400.0, min(1500.0, float(uscf)))
    _place[name] = {"est": est, "asked": [], "right": 0, "uscf": uscf}
    return _place_next(name)


def _place_next(name):
    s = _place[name]
    if len(s["asked"]) >= PLACE_N:
        return _place_finish(name)
    pool = [p for p in content.PUZZLES if p["id"] not in s["asked"]]
    pz = min(pool, key=lambda p: abs(p["rating"] - s["est"]))
    s["asked"].append(pz["id"])
    return {"done": False, "n": len(s["asked"]), "total": PLACE_N, "ref": "puzzle:" + pz["id"]}


def placement_answer(name, ref, correct, uscf=None):
    s = _place.get(name)
    if not s:
        return placement_start(name, uscf)
    pz = PUZZLE_BY_ID[ref.split(":")[1]]
    p = _expected(s["est"], pz["rating"])
    s["est"] += 110 * ((1 if correct else 0) - p)
    s["right"] += 1 if correct else 0
    _bump_theme(name, pz["theme"], correct)
    return _place_next(name)


def level_for(r):
    return 1 if r < 650 else 2 if r < 900 else 3 if r < 1050 else 4 if r < 1200 else 5


def _place_finish(name):
    s = _place.pop(name)
    est = s["est"]
    lvl = level_for(est)
    game_level = max(1, min(8, int((est - 300) // 150) + 1))
    # Placement is a rough guess (puzzles only), so stay modest about it.

    def f(p):
        p["rating"] = round(est, 0)
        p["placed"] = True
        p["start_level"] = lvl
        p["placed_on"] = today()
        p["suggested_game_level"] = game_level

    update_player(name, f)
    return {"done": True, "rating": round(est), "level": lvl, "right": s["right"], "total": PLACE_N,
            "game_level": game_level}


def _bump_theme(name, theme, correct):
    def f(p):
        t = p["themes"].setdefault(theme, [0, 0])
        t[1] += 1
        t[0] += 1 if correct else 0
    update_player(name, f)


# ------------------------------------------------------------------ lessons
def curriculum_for(p):
    return [l for l in LESSONS if l["level"] >= p["start_level"] or l["id"] in p["completed"]]


def next_lesson(p):
    for l in LESSONS:
        if l["id"] not in p["completed"] and l["level"] >= p["start_level"]:
            return l
    for l in LESSONS:
        if l["id"] not in p["completed"]:
            return l
    return None


def lesson_summary(l):
    return {"id": l["id"], "title": l["title"], "icon": l["icon"], "level": l["level"], "steps": len(l["steps"])}


BADGES = [
    ("first_lesson", "First Lesson", lambda p: len(p["completed"]) >= 1),
    ("streak3", "3-Day Streak", lambda p: p["best_streak"] >= 3),
    ("streak7", "7-Day Streak", lambda p: p["best_streak"] >= 7),
    ("lessons10", "10 Lessons Done", lambda p: len(p["completed"]) >= 10),
    ("first_win", "First Win vs Bot", lambda p: any(g["result"] == "win" for g in p["games"])),
    ("puzzles10", "Puzzle Master (10)", lambda p: p["puzzles_solved"] >= 10),
    ("games5", "5 Games Played", lambda p: len(p["games"]) >= 5),
]


def state(name):
    p = get_player(name)
    if not p:
        return None
    nl = next_lesson(p)
    done_today = p["last_lesson_date"] == today()
    streak = p["streak"]
    if p["last_lesson_date"] not in (today(), (dt.date.today() - dt.timedelta(days=1)).isoformat()):
        streak = 0
    return {
        "name": name, "rating": p["rating"], "level": p["start_level"], "placed": p["placed"],
        "xp": p["xp"], "streak": streak, "completed": len(p["completed"]), "total_lessons": len(LESSONS),
        "done_today": done_today, "next": lesson_summary(nl) if nl else None,
        "badges": [{"id": i, "name": n} for i, n, c in BADGES if c(p)],
        "suggested_game_level": p.get("suggested_game_level", 1),
        "games": len(p["games"]), "tournaments": p["tournaments"][-5:],
    }


def complete_lesson(name, lesson_id, mistakes):
    def f(p):
        first = lesson_id not in p["completed"]
        if first:
            p["completed"].append(lesson_id)
        p["lesson_log"].append({"id": lesson_id, "date": today(), "mistakes": mistakes})
        gained = 0
        if p["last_lesson_date"] != today():
            y = (dt.date.today() - dt.timedelta(days=1)).isoformat()
            p["streak"] = p["streak"] + 1 if p["last_lesson_date"] == y else 1
            p["best_streak"] = max(p["best_streak"], p["streak"])
            p["last_lesson_date"] = today()
            gained = 20
        gained += 5 if first else 0
        p["xp"] += gained
        return {"xp_gained": gained, "streak": p["streak"], "first": first}

    return update_player(name, f)


# ------------------------------------------------------------------ puzzles
def next_puzzle(name):
    import random
    p = get_player(name)
    solved_recent = None
    r = p["rating"]
    weak = sorted(p["themes"].items(), key=lambda kv: (kv[1][0] + 1) / (kv[1][1] + 2))
    cands = [z for z in content.PUZZLES if abs(z["rating"] - r) <= 400]
    if weak and random.random() < 0.6:
        wt = weak[0][0]
        c2 = [z for z in cands if z["theme"] == wt]
        cands = c2 or cands
    cands = cands or content.PUZZLES
    return random.choice(cands)["id"]


def puzzle_result(name, pid, correct):
    pz = PUZZLE_BY_ID[pid]

    def f(p):
        t = p["themes"].setdefault(pz["theme"], [0, 0])
        t[1] += 1
        t[0] += 1 if correct else 0
        if correct:
            p["puzzles_solved"] += 1
            p["xp"] += 5
        p["rating"] = round(p["rating"] + 6 * ((1 if correct else 0) - _expected(p["rating"], pz["rating"])), 1)

    update_player(name, f)


# ------------------------------------------------------------------ games
def review_game(engine, moves_uci, user_color):
    board = chess.Board()
    findings, counts = [], {"blunder": 0, "mistake": 0, "inaccuracy": 0}
    phases = {"opening": 0, "middlegame": 0, "endgame": 0}
    for i, u in enumerate(moves_uci):
        mv = chess.Move.from_uci(u)
        if board.turn == user_color and len(findings) < 40:
            before, best = engine.evaluate(board, depth=7)
            san = board.san(mv)
            best_san = board.san(best) if best and best != mv else None
            board.push(mv)
            if board.is_game_over():
                after = -(-MATE if board.is_checkmate() else 0)
                after = MATE if board.is_checkmate() else 0
            else:
                after = -engine.evaluate(board, depth=7)[0]
            loss = max(0, before - after)
            if best_san and loss >= 70:
                kind = "blunder" if loss >= 300 else "mistake" if loss >= 150 else "inaccuracy"
                counts[kind] += 1
                n = (i // 2) + 1
                phase = "opening" if n <= 10 else "endgame" if len(board.piece_map()) <= 12 else "middlegame"
                if kind != "inaccuracy":
                    phases[phase] += 1
                if kind != "inaccuracy" or len(findings) < 3:
                    findings.append({"move_no": n, "played": san, "better": best_san, "kind": kind, "loss": int(loss)})
        else:
            board.push(mv)
    worst = sorted(findings, key=lambda f: -f["loss"])[:3]
    return {"counts": counts, "phases": phases, "worst": worst}


def finish_game(name, level, color, result, moves, tc, review):
    bot = LEVELS[level]["elo"]
    score = {"win": 1, "draw": 0.5, "loss": 0}[result]

    def f(p):
        k = 32 if len(p["games"]) < 10 else 20
        p["rating"] = round(p["rating"] + k * (score - _expected(p["rating"], bot)), 1)
        p["games"].append({
            "date": today(), "level": level, "color": color, "result": result, "moves": len(moves) // 2,
            "tc": tc, "blunders": review["counts"]["blunder"], "mistakes": review["counts"]["mistake"],
            "phases": review["phases"], "opening": " ".join(moves[:6]),
        })
        p["xp"] += 10 + (10 if result == "win" else 0)
        return {"rating": p["rating"]}

    return update_player(name, f)


# ------------------------------------------------------------------ tournament prep
def parse_tc(tc):
    try:
        a = tc.replace(" ", "").split("+")[0].split("|")[0]
        base = float(a.split("/")[-1])
        return base
    except Exception:
        return 30.0


def tournament_plan(name, tname, date_str, tc, rounds):
    p = get_player(name)
    try:
        days_left = (dt.date.fromisoformat(date_str) - dt.date.today()).days
    except Exception:
        days_left = 7
    days_left = max(0, days_left)
    games = p["games"]
    recent = games[-10:]
    n = len(recent)
    wins = sum(g["result"] == "win" for g in recent)
    draws = sum(g["result"] == "draw" for g in recent)
    score_pct = round(100 * (wins + 0.5 * draws) / n) if n else None
    bl = round(sum(g["blunders"] for g in recent) / n, 1) if n else None
    mi = round(sum(g["mistakes"] for g in recent) / n, 1) if n else None
    phases = {"opening": 0, "middlegame": 0, "endgame": 0}
    for g in recent:
        for k, v in g.get("phases", {}).items():
            phases[k] += v
    by_color = {}
    for c in ("white", "black"):
        gs = [g for g in recent if g["color"] == c]
        if gs:
            by_color[c] = round(100 * sum({"win": 1, "draw": .5, "loss": 0}[g["result"]] for g in gs) / len(gs))
    themes = sorted(((t, v[0], v[1]) for t, v in p["themes"].items() if v[1] >= 1), key=lambda x: x[1] / x[2])
    weak = [t for t in themes if t[1] / t[2] < 0.7][:3]
    untested = [t for t in content.THEME_LESSONS if t not in p["themes"]][:3]

    findings = []
    if n < 3:
        findings.append("Only %d recent games vs the bots: play a few more so I can learn your style." % n)
    if bl is not None and bl >= 1:
        findings.append("Average %.1f blunders per game. Main focus: a blunder check before every move." % bl)
    if phases["opening"] >= max(2, phases["middlegame"] + phases["endgame"]):
        findings.append("Most big mistakes happen in the opening. Review your opening lines.")
    elif phases["endgame"] > phases["middlegame"] and phases["endgame"] >= 2:
        findings.append("Mistakes in endgames: practise king and rook mates, promotion and opposition.")
    elif phases["middlegame"] >= 2:
        findings.append("Mistakes in the middlegame: practise tactics (forks, pins, skewers).")
    if len(by_color) == 2 and abs(by_color["white"] - by_color["black"]) >= 40:
        worse = "white" if by_color["white"] < by_color["black"] else "black"
        findings.append("Weaker with %s (%d%% vs %d%%). Practise openings with that colour." % (worse, by_color[worse], by_color["black" if worse == "white" else "white"]))
    for t, r, tot in weak:
        findings.append("Puzzle theme '%s': %d/%d correct, needs practice." % (t, r, tot))
    if not findings:
        findings.append("Nothing alarming in your history. Keep the routine and stay calm.")

    # Lessons to review
    review = []
    for t, _, _ in weak:
        review += content.THEME_LESSONS.get(t, [])
    for t in untested:
        review += content.THEME_LESSONS.get(t, [])[:1]
    if phases["opening"] >= 2:
        review += [x for x in ("opening_principles", "scholars", "italian", "london") if x in p["completed"] or True][:2]
    review = [x for x in dict.fromkeys(review) if x in LESSON_BY_ID][:6]
    if not review:
        review = ["opening_principles", "king_safety"]

    base = parse_tc(tc)
    tc_note = ("Fast game (%d min): decide quickly in the opening, spend time only on critical moves." % base if base <= 15
               else "Slow game (%d min): use your time. Spend 1-2 minutes on important moves and always do a blunder check." % base)

    level = LESSON_BY_ID  # noqa
    openings = _opening_advice(p)
    plan = []
    drills = max(1, min(days_left, 6))
    for d in range(drills):
        label = "In %d days" % (days_left - d) if days_left else "Today"
        if d == drills - 1 and days_left:
            plan.append({"day": "Day before", "task": "Light day: 5 easy puzzles, pack your bag, bring a pen and a scoresheet, sleep early."})
        elif d % 3 == 0:
            plan.append({"day": label, "task": "Review lesson: %s. Then 5 puzzles." % LESSON_BY_ID[review[d // 3 % len(review)]]["title"] if review else "Puzzles"})
        elif d % 3 == 1:
            plan.append({"day": label, "task": "Play 1 game vs level %d bot with the tournament clock (%s)." % (max(1, min(8, int((p['rating'] - 300) // 150) + 1)), tc)})
        else:
            plan.append({"day": label, "task": "Replay your last game review and fix the main mistake. Do 5 puzzles on your weakest theme."})
    checklist = [
        "Sleep 9+ hours the night before, eat breakfast, bring water and a snack.",
        "Before EVERY move: (1) What did my opponent just do? (2) Is anything of mine hanging? (3) Is my move safe?",
        "Touch-move rule: if you touch a piece you must move it. Think first, then touch.",
        "Write down every move on your scoresheet (required in most USCF sections).",
        "Press the clock with the same hand that moved the piece.",
        "Shake hands, tell the director if something is wrong, and do not argue.",
        "After each game: forget it. Win or lose, reset before the next round.",
    ]
    if rounds and int(rounds) >= 4:
        checklist.append("Multiple rounds: eat and stretch between games. Tired players blunder more late in the day.")
    rec = {"name": tname, "date": date_str, "tc": tc, "rounds": rounds, "planned_on": today()}

    def f(pp):
        pp["tournaments"].append(rec)

    update_player(name, f)
    warm = [z["id"] for z in content.PUZZLES if abs(z["rating"] - p["rating"]) <= 300][:5]
    return {"days_left": days_left, "rating": p["rating"], "recent": {"games": n, "score_pct": score_pct, "blunders": bl, "mistakes": mi, "by_color": by_color},
            "findings": findings, "review": [lesson_summary(LESSON_BY_ID[x]) for x in review], "openings": openings,
            "plan": plan, "tc_note": tc_note, "checklist": checklist, "warm_up": warm}


def _opening_advice(p):
    done = set(p["completed"])
    r = p["rating"]
    white = "1.e4 and the Italian Game (e4, Nf3, Bc4)" if "italian" in done else "1.e4 e5 2.Nf3 Nc6 3.Bc4: learn the Italian Game"
    if "london" in done:
        white = "London System (d4, Bf4, e3, Nf3): same plan every game"
    black_e4 = "Caro-Kann (...c6, ...d5)" if "caro_kann" in done else "1...e5 and develop knights and bishops"
    black_d4 = "1...d5 and develop with ...Nf6, ...e6" if r < 1100 else "1...d5 or 1...Nf6 with a solid setup"
    return {"white": white, "black_vs_e4": black_e4, "black_vs_d4": black_d4,
            "tip": "Pick ONE opening for each colour and stay with it for the tournament. Do not learn new openings in the last week."}
