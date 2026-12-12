"use strict";
const $ = (s, r = document) => r.querySelector(s);
const app = $("#app");
let player = null;
try { player = localStorage.getItem("cc_player"); } catch (e) {}

async function api(path, body) {
  const opt = body === undefined ? {} : { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body) };
  const r = await fetch(path, opt);
  return r.json();
}
const h = (html) => { const d = document.createElement("div"); d.innerHTML = html; return d; };
const esc = (s) => String(s).replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]));
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));

function confetti(n = 40) {
  const box = $("#confetti");
  const em = ["🎉", "⭐", "♞", "♛", "✨", "🏆"];
  for (let i = 0; i < n; i++) {
    const e = document.createElement("i");
    e.textContent = em[i % em.length];
    e.style.left = Math.random() * 100 + "vw";
    e.style.animationDelay = Math.random() * 0.8 + "s";
    box.appendChild(e);
    setTimeout(() => e.remove(), 3500);
  }
}

// ---------------------------------------------------------------- board
const GLYPH = { k: "♚", q: "♛", r: "♜", b: "♝", n: "♞", p: "♟" };
class Board {
  constructor(parent, onMove, orientation = "white") {
    this.el = document.createElement("div");
    this.el.className = "board";
    parent.appendChild(this.el);
    this.onMove = onMove;
    this.orientation = orientation;
    this.sel = null;
    this.locked = false;
    this.info = { moves: [] };
    this.last = null;
    this.hintSq = null;
  }
  parse(fen) {
    const map = {};
    fen.split(" ")[0].split("/").forEach((row, i) => {
      let f = 0;
      for (const ch of row) {
        if (/\d/.test(ch)) f += +ch;
        else { map["abcdefgh"[f] + (8 - i)] = ch; f++; }
      }
    });
    return map;
  }
  async set(fen, opts = {}) {
    this.fen = fen;
    this.last = opts.last || null;
    this.hintSq = opts.hint || null;
    this.sel = null;
    this.pieces = this.parse(fen);
    this.info = await api("/api/legal", { fen });
    this.render();
  }
  render() {
    const files = this.orientation === "white" ? "abcdefgh" : "hgfedcba";
    const ranks = this.orientation === "white" ? [8, 7, 6, 5, 4, 3, 2, 1] : [1, 2, 3, 4, 5, 6, 7, 8];
    const targets = this.sel ? this.info.moves.filter((m) => m.startsWith(this.sel)).map((m) => m.slice(2, 4)) : [];
    const kingSq = this.info.check ? Object.keys(this.pieces).find((s) => this.pieces[s] === (this.info.turn === "white" ? "K" : "k")) : null;
    this.el.innerHTML = "";
    for (const r of ranks) for (const f of files) {
      const sq = f + r, p = this.pieces[sq];
      const d = document.createElement("div");
      d.className = "sq " + ((files.indexOf(f) + ranks.indexOf(r)) % 2 === 0 ? "l" : "d");
      if (this.sel === sq) d.classList.add("sel");
      if (this.last && (this.last.slice(0, 2) === sq || this.last.slice(2, 4) === sq)) d.classList.add("last");
      if (this.hintSq && (this.hintSq.slice(0, 2) === sq || this.hintSq.slice(2, 4) === sq)) d.classList.add("hint");
      if (targets.includes(sq)) d.classList.add(p ? "cap" : "dot");
      if (kingSq === sq) d.classList.add("chk");
      if (p) {
        const s = document.createElement("span");
        s.className = p === p.toUpperCase() ? "pw" : "pb";
        s.textContent = GLYPH[p.toLowerCase()] + "︎";
        d.appendChild(s);
      }
      d.onclick = () => this.click(sq);
      this.el.appendChild(d);
    }
  }
  click(sq) {
    if (this.locked) return;
    if (this.sel && this.info.moves.some((m) => m.startsWith(this.sel + sq))) {
      let uci = this.sel + sq;
      const pc = this.pieces[this.sel];
      if (pc && pc.toLowerCase() === "p" && (sq[1] === "8" || sq[1] === "1")) uci += "q";
      this.sel = null;
      this.onMove(uci);
      return;
    }
    const mine = this.info.moves.some((m) => m.startsWith(sq));
    this.sel = mine && this.sel !== sq ? sq : null;
    this.render();
  }
}

// ---------------------------------------------------------------- exercises
// opts.oneShot: first wrong answer ends the exercise (used in the placement test)
async function runExercise(ref, box, opts = {}) {
  const st = await api("/api/ex/start", { ref });
  box.innerHTML = "";
  const prompt = h(`<h3>${esc(st.prompt)}</h3>`);
  const msg = h("<div></div>");
  const ctl = h("<div></div>");
  box.append(prompt);
  let mistakes = 0;
  const say = (t, c = "info") => { msg.innerHTML = t ? `<div class="msg ${c}">${t}</div>` : ""; };

  return new Promise(async (resolve) => {
    const finish = (extra = {}) => {
      ctl.innerHTML = "";
      const b = h(`<button class="big good">${opts.nextLabel || "Next ➜"}</button>`).firstChild;
      b.onclick = () => resolve({ mistakes, ...extra });
      ctl.append(b);
    };
    if (st.type === "quiz") {
      const q = h('<div class="quiz"></div>');
      st.choices.forEach((c, i) => {
        const b = document.createElement("button");
        b.textContent = c;
        b.onclick = async () => {
          const r = await api("/api/ex/quiz", { ref, choice: i });
          if (r.correct) {
            b.classList.add("right");
            say("✅ Correct! " + esc(r.explain), "good"); confetti(15);
            q.querySelectorAll("button").forEach((x) => (x.disabled = true));
            finish();
          } else {
            b.classList.add("wrong"); mistakes++;
            if (opts.oneShot) { say("Not this time. Next one!", "bad"); q.querySelectorAll("button").forEach((x) => (x.disabled = true)); finish({ failed: true }); }
            else say("Try another answer.", "bad");
          }
        };
        q.append(b);
      });
      if (st.fen) {
        const dw = document.createElement("div");
        box.append(dw);
        const db = new Board(dw, () => {}, st.orientation);
        db.locked = true;
        await db.set(st.fen);
      }
      box.append(q, msg, ctl);
      return;
    }
    if (st.type === "play") {
      const pw = document.createElement("div");
      box.append(pw, msg, ctl);
      let pfen = st.fen, used = 0, pover = false;
      const qch = st.orientation === "white" ? "Q" : "q";
      const qcount = (f) => (f.split(" ")[0].match(new RegExp(qch, "g")) || []).length;
      const q0 = qcount(st.fen);
      const win = () => { pover = true; say("🎉 " + esc(st.explain || "You did it!"), "good"); confetti(40); finish(); };
      const lose = (t) => {
        pover = true; mistakes++; say(esc(t), "bad"); ctl.innerHTML = "";
        const rb = h('<button class="big">Try again</button>').firstChild;
        rb.onclick = async () => { pover = false; used = 0; pfen = st.fen; ctl.innerHTML = ""; ctl.append(hb); await pb.set(pfen); pb.locked = false; say("Fresh start. Your move!", "info"); };
        ctl.append(rb);
      };
      const pb = new Board(pw, async (uci) => {
        if (pover) return;
        pb.locked = true;
        const r = await api("/api/game/move", { fen: pfen, uci, level: st.level, history: [] });
        if (r.error) { pb.locked = false; return; }
        used++;
        if (st.goal === "promote" && qcount(r.fen_user) > q0) { await pb.set(r.fen_user, { last: uci }); return win(); }
        pfen = r.fen;
        await pb.set(pfen, { last: r.reply || uci });
        if (r.status) {
          if (r.status === "checkmate" && r.winner === "user") return win();
          return lose("The game ended without a win (" + r.status + "). Try again, and watch out for stalemate!");
        }
        if (used >= st.max_moves) return lose("Out of moves. Try to be more direct!");
        say("Your move. Moves used: " + used + "/" + st.max_moves, "info");
        pb.locked = false;
      }, st.orientation);
      await pb.set(pfen);
      say("Play it out against the computer. Moves: 0/" + st.max_moves, "info");
      const hb = h('<button class="big alt">💡 Hint</button>').firstChild;
      hb.onclick = async () => {
        const r = await api("/api/game/hint", { fen: pfen });
        say("💡 " + esc(st.hint || "") + " Engine suggests: " + esc(r.san), "info");
      };
      ctl.append(hb);
      return;
    }
    const bw = document.createElement("div");
    box.append(bw, msg, ctl);
    let ply = st.ply, fen = st.fen, done = false;
    const board = new Board(bw, async (uci) => {
      if (done) return;
      board.locked = true;
      const r = await api("/api/ex/move", { ref, ply, uci });
      if (r.result === "wrong") {
        mistakes++;
        if (opts.oneShot) {
          done = true;
          say("Not this time. On to the next one!", "bad");
          await board.set(fen); board.locked = true; finish({ failed: true }); return;
        }
        say("Not quite, try again!" + (mistakes >= 2 && st.hint ? " 💡 Hint: " + esc(st.hint) : ""), "bad");
        await board.set(fen); board.locked = false; return;
      }
      fen = r.fen;
      if (r.result === "ok") {
        say("Good move! " + esc(r.note || "Keep going."), "good");
        ply = r.ply;
        await board.set(fen, { last: r.reply });
        board.locked = false;
      } else {
        done = true;
        await board.set(fen, { last: r.reply || uci });
        board.locked = true;
        say("🎉 " + esc((r.note ? r.note + " " : "") + (r.explain || "Well done!")), "good");
        confetti(30);
        finish();
      }
    }, st.orientation);
    await board.set(fen, { last: st.last });
    say("Your move!", "info");
    const hb = h('<button class="big alt">💡 Hint</button>').firstChild;
    hb.onclick = () => say(st.hint ? "💡 " + esc(st.hint) : "Look at every piece and ask: what can it attack?", "info");
    if (!opts.oneShot) ctl.append(hb);
    if (opts.oneShot) {
      const sk = h('<button class="big alt">I don\'t know</button>').firstChild;
      sk.onclick = () => { done = true; mistakes++; board.locked = true; say("That's okay! Next one.", "info"); finish({ failed: true }); };
      ctl.append(sk);
    }
  });
}

// ---------------------------------------------------------------- navigation
const views = {};
function go(v, arg) {
  document.querySelectorAll("nav button").forEach((b) => b.classList.toggle("on", b.dataset.go === v));
  if (!player && v !== "login") return go("login");
  app.innerHTML = "";
  window.scrollTo(0, 0);
  views[v](arg);
}
$("#nav").onclick = (e) => { const g = e.target.dataset && e.target.dataset.go; if (g) go(g); };

views.login = async () => {
  $("#nav").hidden = true;
  const { players, engine } = await api("/api/players");
  app.innerHTML = `<div class="card"><h1>Welcome to Chess Coach! ♞</h1>
    <p>Who is playing today?</p><div id="pl"></div>
    <h3>New player</h3>
    <input id="nm" placeholder="Name"> <input id="us" type="number" placeholder="USCF rating (optional)">
    <button class="big" id="add">Start</button>
    <p style="opacity:.6;font-size:14px">Chess engine: ${esc(engine)}</p></div>`;
  players.forEach((p) => {
    const b = h(`<button class="big">${esc(p)}</button>`).firstChild;
    b.onclick = () => pick(p);
    $("#pl").append(b);
  });
  $("#add").onclick = async () => {
    const n = $("#nm").value.trim();
    if (!n) return;
    await api("/api/player", { name: n, uscf: +$("#us").value || null });
    pick(n);
  };
  async function pick(p) {
    player = p;
    try { localStorage.setItem("cc_player", p); } catch (e) {}
    $("#nav").hidden = false;
    $("#who").innerHTML = `👤 ${esc(p)} <button class="big alt" style="padding:2px 10px;font-size:14px" id="sw">switch</button>`;
    $("#sw").onclick = () => { player = null; try { localStorage.removeItem("cc_player"); } catch (e) {} $("#who").innerHTML = ""; go("login"); };
    const s = await api("/api/state?player=" + encodeURIComponent(p));
    go(s.placed ? "home" : "placement");
  }
  if (player && players.includes(player)) pick(player);
};

views.home = async () => {
  const s = await api("/api/state?player=" + encodeURIComponent(player));
  const nxt = s.next;
  app.innerHTML = `<div class="card"><h1>Hi ${esc(s.name)}! 👋</h1>
    <span class="stat">🔥 Streak: ${s.streak} day${s.streak === 1 ? "" : "s"}</span>
    <span class="stat">⭐ XP: ${s.xp}</span>
    <span class="stat">📈 Rating: ~${Math.round(s.rating)}</span>
    <span class="stat">📚 ${s.completed}/${s.total_lessons} lessons</span>
    <div style="margin-top:8px">${s.badges.map((b) => `<span class="badge">🏅 ${esc(b.name)}</span>`).join("")}</div></div>
    <div class="card" id="today"></div>
    <div class="card"><h3>More fun</h3>
      <button class="big" data-g="puzzles">🧩 Puzzle time</button>
      <button class="big" data-g="play">🎮 Play a game</button>
      <button class="big alt" data-g="prep">🏆 Get ready for a tournament</button></div>`;
  const t = $("#today");
  if (!s.placed) {
    t.innerHTML = `<h2>First, let's find your level</h2><p>8 quick puzzles. No stress, just do your best!</p><button class="big" data-g="placement">Start the test</button>`;
  } else if (!nxt) {
    t.innerHTML = `<h2>🏆 You finished every lesson!</h2><p>Replay any lesson from the Lessons page, play games, or do puzzles.</p>`;
  } else if (s.done_today) {
    t.innerHTML = `<h2>✅ Today's lesson is done!</h2><p>Come back tomorrow for: <b>${nxt.icon} ${esc(nxt.title)}</b></p><button class="big alt" data-l="${nxt.id}">Peek at it anyway</button>`;
  } else {
    t.innerHTML = `<h2>Today's lesson</h2><h1>${nxt.icon} ${esc(nxt.title)}</h1><button class="big" data-l="${nxt.id}">▶ Start lesson</button>`;
  }
  app.onclick = (e) => {
    if (e.target.dataset.g) go(e.target.dataset.g);
    if (e.target.dataset.l) go("lesson", e.target.dataset.l);
  };
};

views.lessons = async () => {
  const { lessons } = await api("/api/lessons?player=" + encodeURIComponent(player));
  const names = { 1: "Level 1: Basics", 2: "Level 2: First Tactics", 3: "Level 3: Openings & Patterns", 4: "Level 4: Stronger Ideas",
    5: "Level 5: Think Like a Strong Player", 6: "Level 6: Strategy & Plans", 7: "Level 7: Endgame Technique" };
  app.innerHTML = "";
  for (const lv of [1, 2, 3, 4, 5, 6, 7]) {
    const c = h(`<div class="card"><h2>${names[lv]} <button class="big alt" style="font-size:14px;padding:4px 10px" data-start="${lv}">Start my daily lessons here</button></h2><div class="grid"></div></div>`);
    c.querySelector("[data-start]").onclick = async () => { await api("/api/level", { player, level: lv }); alert("Done! Your daily lessons now start at level " + lv + "."); go("home"); };
    lessons.filter((l) => l.level === lv).forEach((l) => {
      const t = h(`<div class="tile ${l.done ? "done" : ""}"><div style="font-size:28px">${l.icon}</div><b>${esc(l.title)}</b><div>${l.done ? "✅ done" : l.steps + " step" + (l.steps > 1 ? "s" : "")}</div></div>`).firstChild;
      t.onclick = () => go("lesson", l.id);
      c.querySelector(".grid").append(t);
    });
    app.append(c);
  }
};

views.lesson = async (id) => {
  const L = await api("/api/lesson?id=" + id);
  const card = h(`<div class="card"><h1>${L.icon} ${esc(L.title)}</h1>${L.intro.map((p) => `<p>${esc(p)}</p>`).join("")}<button class="big" id="go">Let's practice ➜</button></div>`);
  app.append(card);
  $("#go").onclick = async () => {
    let total = 0;
    for (let i = 0; i < L.steps; i++) {
      const box = h(`<div class="card"><div class="bar"><i style="width:${(i / L.steps) * 100}%"></i></div></div>`);
      app.innerHTML = ""; app.append(box);
      const inner = document.createElement("div");
      box.append(inner);
      const r = await runExercise(`lesson:${id}:${i}`, inner, { nextLabel: i === L.steps - 1 ? "Finish ✔" : "Next ➜" });
      total += r.mistakes;
    }
    const res = await api("/api/lesson/complete", { player, id, mistakes: total });
    confetti(70);
    app.innerHTML = `<div class="card"><h1>🎉 Lesson complete!</h1><p>+${res.xp_gained} XP &nbsp; 🔥 Streak: ${res.streak} day(s)</p>
      <p>${total === 0 ? "Perfect, no mistakes!" : "Nice work, you had " + total + " slip(s). You'll see this again soon."}</p>
      <button class="big" id="h">Home</button> <button class="big alt" id="p">Do some puzzles</button></div>`;
    $("#h").onclick = () => go("home");
    $("#p").onclick = () => go("puzzles");
  };
};

views.puzzles = async () => {
  const { ref } = await api("/api/puzzle/next?player=" + encodeURIComponent(player));
  const box = h('<div class="card"></div>');
  app.append(box);
  const r = await runExercise(ref, box, { nextLabel: "Next puzzle ➜" });
  await api("/api/puzzle/result", { player, ref, correct: r.mistakes === 0 });
  go("puzzles");
};

views.placement = async (st) => {
  if (!st) {
    app.innerHTML = `<div class="card"><h1>Find your level 🎯</h1><p>8 puzzles that get harder or easier depending on your answers. Do your best!</p>
      <p>USCF rating (if you have one): <input id="us" type="number" placeholder="optional"></p><button class="big" id="s">Start</button></div>`;
    $("#s").onclick = async () => views.placement(await api("/api/placement/start", { player, uscf: +$("#us").value || null }));
    return;
  }
  if (st.done) {
    confetti(80);
    app.innerHTML = `<div class="card"><h1>🏁 All done!</h1><p>You solved ${st.right} of ${st.total}.</p>
      <p>Estimated rating: <b>~${st.rating}</b> &nbsp; Starting at <b>Level ${st.level}</b>.</p>
      <p>Suggested bot to play: <b>Level ${st.game_level}</b>. Lessons from the earlier levels are still in the Lessons page if you want to review.</p>
      <button class="big" id="h">Go home</button></div>`;
    $("#h").onclick = () => go("home");
    return;
  }
  app.innerHTML = "";
  const box = h(`<div class="card"><div class="bar"><i style="width:${((st.n - 1) / st.total) * 100}%"></i></div><h3>Question ${st.n} of ${st.total}</h3><div id="ex"></div></div>`);
  app.append(box);
  const r = await runExercise(st.ref, $("#ex", box), { oneShot: true });
  views.placement(await api("/api/placement/answer", { player, ref: st.ref, correct: r.mistakes === 0 }));
};

// ---------------------------------------------------------------- play
views.play = async () => {
  const lv = (await api("/api/levels")).levels;
  const s = await api("/api/state?player=" + encodeURIComponent(player));
  app.innerHTML = `<div class="card"><h1>🎮 Play a game</h1>
   <p>Choose your opponent:</p><select id="lv">${Object.entries(lv).map(([k, v]) => `<option value="${k}" ${+k === s.suggested_game_level ? "selected" : ""}>Level ${k}: ${v.name} (~${v.elo})</option>`).join("")}</select>
   <p>Your colour: <select id="col"><option>white</option><option>black</option></select></p>
   <p>Clock: <select id="tc"><option value="">No clock</option><option value="10+0">10 min</option><option value="15+10">15 min + 10 sec</option><option value="30+0">G/30 (30 min)</option></select></p>
   <button class="big" id="st">Start game</button></div>`;
  $("#st").onclick = () => startGame(+$("#lv").value, $("#col").value, $("#tc").value, lv);
};

async function startGame(level, color, tc, lv) {
  app.innerHTML = "";
  const wrap = h(`<div class="row"><div class="col" id="bw"></div><div class="col"><div class="card">
    <h3>vs ${esc(lv[level].name)}</h3><div id="clk"></div><div id="gm" class="msg info">Your move!</div>
    <div class="moves" id="mv"></div><br>
    <button class="big alt" id="hint">💡 Hint (3)</button><button class="big alt" id="undo">↩ Take back</button><button class="big alt" id="res">🏳 Resign</button></div>
    <div class="card" id="rev" hidden></div></div></div>`);
  app.append(wrap);
  const START = "rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR w KQkq - 0 1";
  let fen = START, history = [], sans = [], fens = [START], over = false, hints = 3, busy = false;
  let secs = 0, inc = 0, timer = null;
  if (tc) { const [m, i] = tc.split("+"); secs = +m * 60; inc = +i; }
  const fmt = (t) => Math.floor(t / 60) + ":" + String(Math.floor(t % 60)).padStart(2, "0");
  const drawClock = () => { if (tc) $("#clk").innerHTML = `<span class="clock ${busy ? "" : "act"}">${fmt(secs)}</span> your clock`; };
  const stopTimer = () => { clearInterval(timer); timer = null; };
  const tick = () => { timer = setInterval(() => { if (over || busy) return; secs--; drawClock(); if (secs <= 0) end("loss", "⏰ Time ran out!"); }, 1000); };
  const log = () => { $("#mv").innerHTML = sans.map((s, i) => (i % 2 === 0 ? `<b>${i / 2 + 1}.</b> ` : "") + s + " ").join(""); $("#mv").scrollTop = 1e6; };
  const board = new Board($("#bw"), onMove, color);
  const last = () => (history.length ? history[history.length - 1] : null);
  async function end(result, text) {
    if (over) return;
    over = true; stopTimer(); board.locked = true;
    $("#gm").className = "msg " + (result === "win" ? "good" : result === "loss" ? "bad" : "info");
    $("#gm").textContent = text + " Analysing your game...";
    if (result === "win") confetti(80);
    const r = await api("/api/game/finish", { player, level, color, result, moves: history, tc });
    $("#gm").textContent = text;
    const rv = r.review, c = rv.counts;
    $("#rev").hidden = false;
    $("#rev").innerHTML = `<h3>📝 Game review</h3><p>Blunders: <b>${c.blunder}</b> · Mistakes: <b>${c.mistake}</b> · Small slips: <b>${c.inaccuracy}</b></p>
      <p>New rating: ~${Math.round(r.rating)}</p>${rv.worst.length ? "<ul>" + rv.worst.map((w) => `<li>Move ${w.move_no}: you played <b>${esc(w.played)}</b>, better was <b>${esc(w.better)}</b> (${w.kind})</li>`).join("") + "</ul>" : "<p>Clean game, no big mistakes!</p>"}
      <button class="big" id="again">Play again</button>`;
    $("#again").onclick = () => go("play");
  }
  async function afterReply(r) {
    if (r.reply) { history.push(r.reply); sans.push(r.reply_san); fens.push(r.fen); }
    fen = r.fen; log();
    await board.set(fen, { last: last() });
    if (r.status) {
      const w = r.winner;
      if (r.status === "checkmate") return end(w === "user" ? "win" : "loss", w === "user" ? "🎉 Checkmate! You win!" : "Checkmate. The bot wins this time.");
      return end("draw", "Draw (" + r.status + ").");
    }
    $("#gm").className = "msg info"; $("#gm").textContent = (board.info.check ? "Check! " : "") + "Your move!";
  }
  async function onMove(uci) {
    if (over || busy) return;
    busy = true; board.locked = true; drawClock();
    $("#gm").textContent = "Thinking...";
    const r = await api("/api/game/move", { fen, uci, level, history });
    if (r.error) { busy = false; board.locked = false; return; }
    history.push(uci); sans.push(r.san); fens.push(r.fen_user);
    if (tc) secs += inc;
    await afterReply(r);
    busy = false; board.locked = false; drawClock();
  }
  $("#hint").onclick = async () => {
    if (hints <= 0 || over || busy) return;
    hints--; $("#hint").textContent = "💡 Hint (" + hints + ")";
    const r = await api("/api/game/hint", { fen });
    await board.set(fen, { last: last(), hint: r.uci });
    $("#gm").textContent = "Coach suggests: " + r.san;
  };
  $("#undo").onclick = async () => {
    if (over || busy || history.length < 2) return;
    history.splice(-2); sans.splice(-2); fens.splice(-2);
    fen = fens[fens.length - 1]; log();
    await board.set(fen, { last: last() });
  };
  $("#res").onclick = () => { if (!over && confirm("Resign this game?")) end("loss", "You resigned."); };
  await board.set(fen);
  drawClock();
  if (color === "black") {
    busy = true; board.locked = true;
    const r = await api("/api/game/engine_first", { fen, level });
    history.push(r.reply); sans.push(r.reply_san); fens.push(r.fen); fen = r.fen; log();
    await board.set(fen, { last: r.reply });
    busy = false; board.locked = false;
  }
  if (tc) tick();
}

// ---------------------------------------------------------------- tournament prep
views.prep = () => {
  const d = new Date(Date.now() + 7 * 864e5).toISOString().slice(0, 10);
  app.innerHTML = `<div class="card"><h1>🏆 Tournament prep</h1><p>Tell me about the next tournament and I'll build a plan from your lessons, puzzles and games.</p>
   Name <input id="tn" value="Local scholastic"><br>Date <input id="td" type="date" value="${d}"><br>
   Time control <select id="tt"><option>G/30</option><option>G/45</option><option>G/60</option><option>G/10 d5</option><option>G/90</option></select><br>
   Rounds <input id="tr" type="number" value="4" min="1" max="9" style="width:70px"><br>
   <button class="big" id="mk">Make my plan</button></div><div id="plan"></div>`;
  $("#mk").onclick = async () => {
    const r = await api("/api/tournament/plan", { player, name: $("#tn").value, date: $("#td").value, tc: $("#tt").value, rounds: +$("#tr").value });
    const li = (a) => a.map((x) => `<li>${esc(x)}</li>`).join("");
    const rc = r.recent;
    $("#plan").innerHTML = `
     <div class="card"><h2>Where you are</h2><p>${r.days_left} day(s) to go · rating ~${Math.round(r.rating)} · last ${rc.games} bot game(s)${rc.score_pct !== null ? ": " + rc.score_pct + "% score, " + rc.blunders + " blunders/game" : ""}</p><ul>${li(r.findings)}</ul></div>
     <div class="card"><h2>Plan</h2><ul>${r.plan.map((p) => `<li><b>${esc(p.day)}:</b> ${esc(p.task)}</li>`).join("")}</ul></div>
     <div class="card"><h2>Lessons to review</h2>${r.review.map((l) => `<button class="big alt" data-l="${l.id}">${l.icon} ${esc(l.title)}</button>`).join("")}</div>
     <div class="card"><h2>Openings</h2><ul><li>As White: ${esc(r.openings.white)}</li><li>Black vs 1.e4: ${esc(r.openings.black_vs_e4)}</li><li>Black vs 1.d4: ${esc(r.openings.black_vs_d4)}</li></ul><p>${esc(r.openings.tip)}</p></div>
     <div class="card"><h2>Time control</h2><p>${esc(r.tc_note)}</p><h2>Tournament-day checklist</h2><ul>${li(r.checklist)}</ul></div>`;
    $("#plan").onclick = (e) => { if (e.target.dataset.l) go("lesson", e.target.dataset.l); };
  };
};

// ---------------------------------------------------------------- progress
views.me = async () => {
  const p = await api("/api/profile?player=" + encodeURIComponent(player));
  const th = Object.entries(p.themes).map(([t, v]) => `<tr><td>${esc(t)}</td><td style="width:60%"><div class="bar"><i style="width:${(100 * v[0]) / v[1]}%"></i></div></td><td>${v[0]}/${v[1]}</td></tr>`).join("");
  const gm = p.games.slice(-10).reverse().map((g) => `<tr><td>${g.date}</td><td>L${g.level}</td><td>${g.color}</td><td>${g.result}</td><td>${g.blunders}/${g.mistakes}</td></tr>`).join("");
  const tr = p.tournaments.slice().reverse().map((t, i) => `<tr><td>${esc(t.name)}</td><td>${t.date}</td><td>${esc(t.tc)}</td><td>${t.score !== undefined ? esc(t.score) : `<button class="big alt" data-t="${esc(t.name)}">Enter score</button>`}</td></tr>`).join("");
  app.innerHTML = `<div class="card"><h1>⭐ ${esc(p.name)}</h1><p>Rating estimate ~${Math.round(p.rating)} · Level ${p.start_level} · XP ${p.xp} · Best streak ${p.best_streak}</p>
    <button class="big alt" id="re">Retake placement test</button></div>
    <div class="card"><h2>Puzzle skills</h2>${th ? `<table>${th}</table>` : "<p>No puzzles yet.</p>"}</div>
    <div class="card"><h2>Recent games</h2>${gm ? `<table><tr><th>Date</th><th>Bot</th><th>Colour</th><th>Result</th><th>Blunders/Mistakes</th></tr>${gm}</table>` : "<p>No games yet.</p>"}</div>
    <div class="card"><h2>Tournaments</h2>${tr ? `<table><tr><th>Name</th><th>Date</th><th>TC</th><th>Score</th></tr>${tr}</table>` : "<p>None yet.</p>"}</div>`;
  $("#re").onclick = () => go("placement");
  app.onclick = async (e) => {
    if (e.target.dataset.t) {
      const sc = prompt("Final score (for example 2.5/4)?");
      if (sc) { await api("/api/tournament/result", { player, name: e.target.dataset.t, score: sc }); go("me"); }
    }
  };
};

const qp = new URLSearchParams(location.search);
if (qp.get("player")) {
  player = qp.get("player");
  $("#nav").hidden = false;
  $("#who").innerHTML = `👤 ${esc(player)} <button class="big alt" style="padding:2px 10px;font-size:14px" id="sw">switch</button>`;
  go(qp.get("view") || "home");
} else {
  go("login");
}
