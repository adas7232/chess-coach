"""Levels 5-7: thinking process, strategy, model games, endgame technique.
All text is original. Positions are checked by tests/validate_content.py (and by Stockfish with --engine)."""
import chess

from content import START, mv, line, quiz


def after(ucis):
    b = chess.Board()
    for u in ucis.split():
        b.push_uci(u)
    return b.fen()


def dq(q, fen, choices, answer, explain="", orientation="white"):
    """Quiz about a diagram."""
    d = quiz(q, choices, answer, explain)
    d["fen"] = fen
    d["orientation"] = orientation
    return d


def play(prompt, fen, goal, hint="", explain="", level=8, max_moves=40):
    return {"type": "play", "prompt": prompt, "fen": fen, "goal": goal, "level": level,
            "max_moves": max_moves, "hint": hint, "explain": explain}


def notes_line(prompt, moves, notes, user="w", fen=START, explain=""):
    d = line(prompt, moves, user=user, fen=fen, explain=explain)
    d["notes"] = {str(k): v for k, v in notes.items()}
    return d


OPERA_FEN = after("e2e4 e7e5 g1f3 d7d6 d2d4 c8g4 d4e5 g4f3 d1f3 d6e5 f1c4 g8f6 f3b3 d8e7 b1c3 c7c6 c1g5 b7b5 c3b5 c6b5 c4b5 b8d7 e1c1 a8d8 d1d7 d8d7 h1d1 e7e6 b5d7 f6d7")
ITALIAN_NG5 = after("e2e4 e7e5 g1f3 b8c6 f1c4 g8f6 f3g5")
OUTPOST = "4k3/pp3p1p/8/8/2P1P3/2N5/PP3PPP/4K3 w - - 0 1"

LESSONS2 = [
    # =============== LEVEL 5: THINK LIKE A STRONG PLAYER ===============
    {"id": "thinking_routine", "level": 5, "icon": "🧠", "title": "The Thinking Routine",
     "intro": ["Most games at your level are lost to a single oversight, not to bad strategy. Strong players use the same routine on EVERY move so that oversights disappear.",
               "Step 1: What did my opponent's last move do? What is the threat? Step 2: Look at forcing moves for both sides: Checks, Captures, Threats (CCT). Step 3: Pick 2-3 candidate moves. Step 4: Blunder check: after my move, what can they capture or attack?",
               "Slow down on moves that change the position (captures, checks, pawn pushes). Quick, natural moves are fine in quiet positions."],
     "steps": [quiz("What is the FIRST thing to do when your opponent moves?", ["Make a move quickly", "Ask what their move threatens", "Look for a trade", "Check the clock only"], 1,
                    "Their last move almost always created a threat or an idea. Understand it before you move."),
               dq("White just played Ng5 (attacking f7 together with the bishop on c4). What is the threat?", ITALIAN_NG5,
                  ["Nxf7 winning a pawn and forking the queen and rook", "Nxh7", "Qh5 mate", "Nothing, it is a random move"], 0,
                  "f7 has two attackers (bishop and knight) and only one defender (the king). Look at attackers versus defenders."),
               quiz("CCT stands for:", ["Castle, Check, Trade", "Checks, Captures, Threats", "Centre, Control, Tempo", "Calm, Careful, Thoughtful"], 1,
                    "Always list the forcing moves for BOTH sides first."),
               quiz("You found a great-looking attack. What should you still do?", ["Play it instantly", "Blunder check: what can my opponent do after it?", "Offer a draw", "Move the queen"], 1,
                    "A move can be brilliant and still lose to one simple reply.")]},
    {"id": "legal_mate", "level": 5, "icon": "🪤", "title": "Legal's Mate: Don't Be Greedy",
     "intro": ["A classic trap that beginners and intermediate players still fall into. Black pins the knight with ...Bg4, and White 'blunders' the queen on purpose.",
               "The lesson: greedy captures need a blunder check. Taking the queen lets White checkmate with minor pieces."],
     "steps": [notes_line("Play Legal's Mate as White.", ["e2e4", "e7e5", "g1f3", "d7d6", "f1c4", "c8g4", "b1c3", "g7g6", "f3e5", "g4d1", "c4f7", "e8e7", "c3d5"],
                          {5: "The bishop pins the knight to the queen. It looks annoying.", 8: "The bait! The knight takes a pawn and leaves the queen to be captured.",
                           9: "Black grabs the queen... greedy!", 10: "Bxf7+ forces the king to move.", 12: "Nd5 is checkmate. Black's own pieces box the king in."},
                          explain="Three minor pieces beat a queen.")]},
    {"id": "opera_game", "level": 5, "icon": "🎭", "title": "Model Game: The Opera Game",
     "intro": ["Paul Morphy played this game in 1858 at the opera. It shows every opening principle at work: develop pieces, fight for the centre, castle and use open lines.",
               "Play White's moves. After each move read the short comment."],
     "steps": [notes_line("Play Morphy's moves as White.",
                          ["e2e4", "e7e5", "g1f3", "d7d6", "d2d4", "c8g4", "d4e5", "g4f3", "d1f3", "d6e5", "f1c4", "g8f6", "f3b3", "d8e7", "b1c3", "c7c6", "c1g5", "b7b5",
                           "c3b5", "c6b5", "c4b5", "b8d7", "e1c1", "a8d8", "d1d7", "d8d7", "h1d1", "e7e6", "b5d7", "f6d7", "b3b8", "d7b8", "d1d8"],
                          {0: "Claim the centre.", 4: "Open the centre while developing.", 10: "Bishop hits f7, the weakest square.", 12: "Queen threatens both f7 and b7: a double attack.",
                           16: "Develop with a threat: the pinned queen's knight cannot move.", 18: "A sacrifice to open the b-file and keep the initiative.",
                           22: "Castle long: the rook arrives on the open d-file with tempo.", 24: "Rook takes the defender and the d-file is yours.",
                           28: "Sacrifice the bishop to remove the last defender.", 30: "The queen sacrifice! Black's knight must take.", 32: "Rook d8 is checkmate."},
                          explain="Development + open lines + forcing moves beat the king.")]},
    {"id": "mating_patterns", "level": 5, "icon": "🎯", "title": "Mating Patterns",
     "intro": ["Great attackers recognise mating shapes instantly. Learn these and you will see mates in your own games.",
               "Arabian mate: rook and knight trap the king in the corner. Anastasia's mate: knight and rook, with the king's own pawn blocking one escape. Smothered mate: knight against a king boxed in by its own pieces."],
     "steps": [mv("Arabian mate! Checkmate in one.", "7k/R7/5N2/8/8/8/8/6K1 w - - 0 1", ["a7h7"], "Rook to the 7th rank next to the king, protected by the knight.", "The knight guards the rook and covers g8.", kind="mate1"),
               mv("Anastasia's mate! Checkmate in one.", "8/4N1pk/8/8/8/3R4/8/6K1 w - - 0 1", ["d3h3"], "Slide the rook to the h-file. The knight covers g6 and g8.", "The pawn on g7 and the knight cut off every escape.", kind="mate1"),
               mv("Mate in one with the knight.", "6rk/6pp/8/6N1/8/8/8/6K1 w - - 0 1", ["g5f7"], "", "Smothered mate.", kind="mate1"),
               notes_line("Opera Game finale: find the forced mate in two.", ["b3b8", "d7b8", "d1d8"],
                          {0: "Queen sacrifice to drag the knight away from d7.", 2: "Rook mates. The pieces were all pointing at the king."},
                          fen=OPERA_FEN)]},
    {"id": "tactics_motifs", "level": 5, "icon": "⚡", "title": "Tactics: Look for Forcing Moves",
     "intro": ["Tactics come from three ingredients: a target (loose piece, weak king), a pattern (fork, pin, skewer, discovery, deflection) and forcing moves (checks and captures)."],
     "steps": [mv("Discovered check wins the queen.", "4k3/7q/8/8/4B3/8/8/4R1K1 w - - 0 1", ["e4h7"], "Move the bishop so the rook checks.", "Double purpose: check plus capture."),
               mv("Fork the king and rook!", "r3k3/8/8/3N4/8/8/8/4K3 w - - 0 1", ["d5c7"], "", "A knight fork."),
               quiz("A 'loose' piece is one that is:", ["Far from the king", "Undefended", "On the edge", "A pinned piece"], 1, "Undefended pieces are the main targets of tactics.")]},

    # =============== LEVEL 6: STRATEGY AND PLANS ===============
    {"id": "pawn_structure", "level": 6, "icon": "🧱", "title": "Pawn Structure: The Skeleton",
     "intro": ["Pieces move, pawns stay. The pawn structure tells you where to place your pieces and where to attack.",
               "Isolated pawn: no friendly pawn on a neighbouring file. It needs piece protection and the square in front of it is a perfect blockade square for the enemy knight.",
               "Doubled pawns: two pawns on one file. Usually a weakness, but sometimes they give an open file. Passed pawn: no enemy pawn can block or capture it on the way to promotion. Push it with support, and blockade enemy passed pawns."],
     "steps": [dq("Which black pawn is isolated?", "4k3/pp3ppp/8/3p4/8/8/PP3PPP/4K3 w - - 0 1", ["d5", "a7", "g7", "None"], 0, "No black pawn stands on the c or e files."),
               dq("Which white pawn is a passed pawn?", "4k3/pp3ppp/8/8/3P4/8/PP3PPP/4K3 w - - 0 1", ["d4", "a2", "f2", "None"], 0, "Black has no pawns on the c, d or e files to stop it."),
               dq("What is wrong with White's pawns on the c-file?", "4k3/pp3ppp/8/8/8/2P5/PPP2PPP/4K3 w - - 0 1", ["They are doubled and cannot defend each other", "They are passed", "They are too advanced", "Nothing"], 0,
                  "Doubled pawns lose flexibility and often become targets."),
               quiz("You have a passed pawn in the endgame. A good plan is:", ["Ignore it", "Support it with your king and rook and push it", "Trade your rook", "Move it only at the end"], 1, "Passed pawns decide endgames. Pushing supported passed pawns forces the enemy to react."),
               quiz("Your opponent has an isolated pawn. A good plan:", ["Blockade it with a knight and attack it", "Trade all rooks", "Push your own pawns", "Ignore it"], 0, "Blockade the square in front and attack the pawn with pieces.")]},
    {"id": "outposts", "level": 6, "icon": "🏔️", "title": "Outposts: Knights in Safe Homes",
     "intro": ["An outpost is a square deep in enemy territory that cannot be attacked by enemy pawns and is protected by your own pawn. A knight on an outpost is often stronger than a rook.",
               "Look for holes: squares in front of enemy pawns that the enemy can no longer cover with pawns."],
     "steps": [dq("Black has no c- or e-pawns. Which square is a perfect outpost for White's knight?", OUTPOST,
                  ["d5 (supported by c4 and e4, no black pawn can attack it)", "b5", "f5", "a4"], 0,
                  "b5 and f5 can be attacked by ...a6 and ...g6. d5 cannot be attacked by pawns."),
               mv("Jump the knight to the outpost.", OUTPOST, ["c3d5"], "The knight goes to the square discussed above.", "Strong centralised knight. Next: attack b7 and f6."),
               quiz("A good outpost knight is usually supported by:", ["A pawn", "Nothing", "The queen only", "A rook on the edge"], 0, "The knight must not be driven away by pawns and may not be exchanged for free.")]},
    {"id": "good_bad_bishop", "level": 6, "icon": "⛪", "title": "Good and Bad Bishops",
     "intro": ["A bishop is 'bad' when its own pawns stand on its colour of square and block it in. A 'good' bishop sits outside the pawn chain with open diagonals.",
               "Ways to improve a bad bishop: trade it for an enemy piece, move it outside the chain (London bishop to f4 or Bishop to g5), or change the pawns."],
     "steps": [dq("White's bishop is on c1 and all five pawns are on dark squares. Why is it bad?", "4k3/5ppp/8/8/3P4/4P1P1/5P1P/2B1K3 w - - 0 1",
                  ["Its own pawns sit on its colour and block its diagonals", "Bishops are always bad", "It is too close to the king", "It is attacked"], 0, "Move bishops out before locking the pawns."),
               quiz("Two bishops versus bishop and knight (or two knights) in an open position is usually:", ["An advantage for the bishops", "A disadvantage", "Equal always", "Impossible"], 0, "The bishop pair gains power as the board opens."),
               quiz("Which is a good way to treat a bad bishop?", ["Trade it, or get it outside the pawn chain", "Lock more pawns", "Leave it in the corner forever", "Sacrifice it at once"], 0, "Activity is the point.")]},
    {"id": "open_files_rooks", "level": 6, "icon": "🗼", "title": "Rooks: Open Files and the 7th Rank",
     "intro": ["Rooks need open or half-open files. Put them on files where pawns have disappeared. After you take the open file, try to enter on the 7th rank where they attack pawns from the side and trap the king.",
               "Double rooks on the file to increase pressure. Connect your rooks by developing all minor pieces and castling."],
     "steps": [mv("Take the 7th rank.", "r5k1/pp3ppp/8/8/8/8/PP3PPP/2R3K1 w - - 0 1", ["c1c7"], "Which file is open? Put the rook on the enemy's 7th rank.", "The rook on the 7th hits b7 and f7."),
               quiz("Where do rooks belong early in the game?", ["On open or half-open files", "In the corners forever", "In front of pawns", "Next to the queen"], 0, "Rooks are long-range pieces."),
               quiz("What is the main benefit of a rook on the 7th rank?", ["It attacks pawns and confines the king", "It protects the king", "It is safe from trades", "Nothing special"], 0, "Pawns on the 7th rank cannot defend each other sideways.")]},
    {"id": "space_centre", "level": 6, "icon": "🧭", "title": "Space and the Centre",
     "intro": ["More space means more room for your pieces and fewer squares for theirs. Pawns on your 4th and 5th rank control space.",
               "If you have more space, avoid trading too many pieces (you need room!) and keep your pieces active. If your opponent has more space, trade pieces to relieve the pressure and challenge the centre with pawn breaks."],
     "steps": [dq("Which side has more space in the centre?", "4k3/pp3ppp/2p5/8/2PPP3/8/PP3PPP/4K3 w - - 0 1", ["White", "Black", "Equal", "Impossible to say"], 0, "White's pawns control the 4th and 5th ranks."),
               quiz("You are cramped. A good idea is to:", ["Trade pieces", "Add more pieces to the same area", "Move the king out", "Leave all pieces at home"], 0, "Fewer pieces means more room per piece."),
               quiz("A pawn break is:", ["A pawn move that attacks the enemy pawn structure", "A broken pawn", "Resigning with pawns", "Castling"], 0, "Breaks such as ...c5 or ...f5 challenge the centre.")]},
    {"id": "trading_rules", "level": 6, "icon": "🔁", "title": "When to Trade, When Not to",
     "intro": ["Every trade changes the game. Before trading, ask whether it helps your plan.",
               "Trade when you are ahead in material (simplify), when you are cramped (get room), and to remove an enemy attacker. Trade your bad pieces for their good ones. Avoid trading when you are attacking, when you have the bishop pair in an open position, or when it removes a key defender of your own king."],
     "steps": [quiz("You are up a knight in the middlegame. A sensible plan:", ["Trade pieces, avoid risks", "Attack madly with everything", "Move the king to the centre", "Give back the material"], 0, "Simplify when ahead."),
               quiz("You are attacking the enemy king with queen and knight. Your opponent offers a queen trade. You should usually:", ["Avoid it if the attack is strong", "Always accept", "Resign", "Trade all pieces"], 0, "Trades relieve pressure on the defender."),
               quiz("Which piece trade is usually good for you?", ["Your bad bishop for their good knight", "Your good knight for their bad bishop", "Your active rook for their passive rook", "Your queen for a pawn"], 0, "Trade your bad pieces."),
               quiz("You are behind in material. You should:", ["Avoid trades and keep tension", "Trade everything", "Resign", "Castle"], 0, "Keep pieces on the board for counter-chances.")]},
    {"id": "initiative_development", "level": 6, "icon": "🚀", "title": "Initiative and Development Lead",
     "intro": ["Initiative means you make threats and the opponent must respond. A lead in development lets you create threats in the centre before the opponent can coordinate.",
               "Do not waste time: avoid grabbing pawns with the queen when your pieces are undeveloped, and avoid moving the same piece twice in the opening without a reason. When you are ahead in development, open the centre."],
     "steps": [quiz("You have developed 4 pieces and your opponent only 1. The best approach:", ["Open the position and attack", "Close everything", "Trade queens", "Wait"], 0, "Open lines when you are better developed."),
               quiz("Why is early queen raiding to win a pawn risky?", ["It wastes time and the queen can be chased", "The queen is weak", "Pawns are worthless", "It breaks rules"], 0, "Development beats a stolen pawn."),
               quiz("An opponent is slow. The best use of the extra tempo is:", ["Create threats in the centre", "Retreat", "Move the rook pawn", "Draw offer"], 0, "Use tempo for concrete threats.")]},
    {"id": "king_attack", "level": 6, "icon": "👑", "title": "Attacking the King: When and How",
     "intro": ["You attack when you have a good reason: the enemy king is weak, you have more pieces near it, or the centre is open and your opponent has not castled.",
               "Typical ingredients: open files toward the king, pieces (not just pawns) near it, a pawn storm if kings castle on opposite sides, and sacrifices only when you see the follow-up. If you cannot see the end of a sacrifice, don't sacrifice."],
     "steps": [quiz("You castled short and your opponent castled long. A common plan:", ["Pawn storm toward their king", "Move the king to the centre", "Trade all pieces", "Never push pawns"], 0, "Opposite-side castling means pawns can attack the king without exposing your own."),
               quiz("A sacrifice is justified when:", ["You can calculate a forced win or big gain", "It looks pretty", "You are bored", "The opponent is rated lower"], 0, "Never sacrifice on hope."),
               quiz("An uncastled king in the centre with the centre open is:", ["A prime target", "Safe", "Better than castled", "Irrelevant"], 0, "Open lines and the king in the middle attract attacks.")]},
    {"id": "defence_when_worse", "level": 6, "icon": "🛡️", "title": "Defending When You Are Worse",
     "intro": ["Strong players lose fewer games because they defend well. When you are worse: stay calm, look for the opponent's threat, trade the attackers, find 'only moves', and set small traps. Avoid panic pawn moves near your king.",
               "Stalemate tricks and fortress ideas save games in lost endgames. Never resign early at your level."],
     "steps": [quiz("Your position is worse. What is the best attitude?", ["Look for the toughest defence and counter-chances", "Resign", "Attack recklessly", "Hope for a mistake only"], 0, "Make your opponent prove the win."),
               quiz("The best way to reduce enemy pressure is usually to:", ["Trade the attacking pieces", "Move the king out", "Avoid threats", "Play fast"], 0, "Trade queens and active pieces."),
               quiz("You are losing an endgame with a lone king against king and queen. Your best hope:", ["Stalemate", "Resign", "Attack", "Move randomly"], 0, "Keep in mind stalemate tricks.")]},
    {"id": "opening_plans", "level": 6, "icon": "🧩", "title": "Opening Plans, Not Just Moves",
     "intro": ["Do not memorise moves, learn the plan. In 1.e4 e5 positions the plan is: develop with c3 and d4 to claim the centre, castle, then open lines. In Queen's Gambit positions: develop, castle, then use the c-file and the minority attack.",
               "As Black against 1.e4: develop, fight for the centre with ...d5 or ...e5, castle, then find a pawn break. If your opponent leaves a piece hanging, take it. If your opponent is far ahead in development, play safe and trade pieces."],
     "steps": [quiz("In the Italian Game, why play c3 and d4?", ["To build a strong centre", "To free the rook", "To protect the queen", "To block the bishop"], 0, "It claims the centre and gains space."),
               dq("White to move. Which plan is best in this Italian position?", after("e2e4 e7e5 g1f3 b8c6 f1c4 f8c5"),
                  ["c3 followed by d4", "h4 and g4", "Qh5 immediately", "a4 and Ra3"], 0, "Prepare d4 with c3 and fight for the centre."),
               quiz("What do you do if your opponent plays an unfamiliar opening move?", ["Use the opening principles", "Panic", "Resign", "Copy their moves"], 0, "Develop, fight for the centre and castle.")]},
    {"id": "tournament_habits", "level": 6, "icon": "🏆", "title": "Tournament Habits That Win Games",
     "intro": ["Games at 600-1000 are often decided by time management and focus. Use your clock: spend more time at critical moments and play familiar opening moves quickly. Write moves down so you can review later.",
               "After a loss, review the game: find the first big mistake and what you missed. Go to the next round fresh."],
     "steps": [quiz("You have 20 minutes left and a tough decision. What's wise?", ["Spend time on the critical move", "Play instantly", "Offer a draw", "Resign"], 0, "Critical moves deserve time."),
               quiz("After a loss you should:", ["Find your first big mistake and learn", "Blame luck", "Forget the game without a look", "Quit"], 0, "Reviewing your losses is the fastest way to improve."),
               quiz("You are winning on the board. The best way to avoid blundering is:", ["Do a blunder check every move", "Play fast", "Offer a draw", "Trade pawns only"], 0, "Most won games are lost to oversights.")]},

    # =============== LEVEL 7: ENDGAME TECHNIQUE ===============
    {"id": "king_pawn_endings", "level": 7, "icon": "♔", "title": "King and Pawn Endings",
     "intro": ["In pawn endings the king is a fighting piece. Get your king active. A king in front of its pawn on the 6th rank wins against a lone king (except rook pawns).",
               "Opposition: kings face each other with one square between; the player to move must give way. Keep the king in front of your pawn."],
     "steps": [play("Win by promoting the pawn. Your king stands in front of the pawn on the 6th rank.", "4k3/8/4K3/4P3/8/8/8/8 w - - 0 1", "promote",
                    hint="Move the king to d6 or f6 and then push the pawn only with the king guiding it.", explain="King in front of the pawn: the pawn promotes.", max_moves=30),
               quiz("A king in front of its pawn on the 6th rank (not a rook pawn) usually:", ["Wins", "Draws", "Loses", "Depends on colour"], 0, "That is a key winning rule."),
               quiz("What is 'opposition'?", ["Kings face each other with one square between and the opponent must move", "Kings on adjacent squares", "Two pawns together", "A rook on the 7th rank"], 0, "The side NOT to move holds the opposition.")]},
    {"id": "mate_drills", "level": 7, "icon": "🎓", "title": "Mating Drills: Queen and Rook",
     "intro": ["Convert won endings without stalemating. Rule: shrink the box, keep the queen a knight's move away, avoid stalemate by leaving the king a square until you mate. With a rook: use the 'box' method and bring your king."],
     "steps": [play("Checkmate with king and queen against the lone king. Do not stalemate!", "8/8/8/8/3k4/8/8/K6Q w - - 0 1", "mate",
                    hint="Keep the queen a knight's move away and bring your king closer.", explain="Queen and king mate. Remember: avoid stalemate!", max_moves=40, level=4),
               play("Checkmate with king and rook against the lone king.", "8/8/8/3k4/8/8/8/K6R w - - 0 1", "mate",
                    hint="Use the rook to cut the king off, then bring your king up and use the opposition.", explain="Rook and king mate.", max_moves=60, level=4)]},
    {"id": "rook_endings", "level": 7, "icon": "🏰", "title": "Rook Endings: Essential Rules",
     "intro": ["Rook endgames are the most common endgames. Rules of thumb: put your rook behind a passed pawn (yours or theirs). Keep your king active. Cut the enemy king off from the pawn with the rook. Don't put your rook passively in front of its pawn.",
               "The Lucena position is a won rook ending: build a bridge with the rook to shield the king from checks. Study it: it wins many games."],
     "steps": [quiz("Where is the best place for a rook with a passed pawn?", ["Behind the pawn", "In front of the pawn", "On the edge only", "Next to the king"], 0, "A rook behind a passed pawn gains power as the pawn advances."),
               quiz("A passive rook in a rook ending is:", ["Usually bad", "Always good", "Best", "Required"], 0, "Active rooks win and draw; passive rooks lose."),
               play("Lucena position: win by promoting the pawn. Build the bridge!", "1K1k4/1P6/8/8/8/8/r7/2R5 w - - 0 1", "promote",
                    hint="Check with the rook, then place it on the 4th rank to build the bridge.", explain="The bridge shields the king from checks.", max_moves=30)]},
    {"id": "converting_advantage", "level": 7, "icon": "📈", "title": "Converting an Advantage",
     "intro": ["Winning positions are often lost by rushing. Technique: improve your worst piece, trade pieces (especially queens), keep your king safe, create a second weakness, and watch for counterplay and stalemate.",
               "If you are a pawn up in an endgame, make a passed pawn and use your king."],
     "steps": [quiz("You are a piece up. The plan is:", ["Trade pieces and avoid counterplay", "Attack everything", "Move the king to the edge", "Offer a draw"], 0, "Simplify safely."),
               quiz("You are a pawn up in a rook ending. What's the practical plan?", ["Create a passed pawn and activate the king", "Give back the pawn", "Trade rooks to a drawn ending", "Do nothing"], 0, "Make progress with purpose."),
               quiz("What do you do if your opponent has counterplay?", ["Stop it first", "Ignore it", "Resign", "Attack faster"], 0, "Prophylaxis: stop their counterplay before pressing on.")]},
]

PUZZLES2 = [
    {"id": "p_legal", "rating": 900, "theme": "mate1", "fen": after("e2e4 e7e5 g1f3 d7d6 f1c4 c8g4 b1c3 g7g6 f3e5 g4d1 c4f7 e8e7"), "moves": ["c3d5"], "kind": "mate1", "prompt": "Checkmate in one."},
    {"id": "p_arabian", "rating": 1000, "theme": "mate1", "fen": "7k/R7/5N2/8/8/8/8/6K1 w - - 0 1", "moves": ["a7h7"], "kind": "mate1", "prompt": "Checkmate in one."},
    {"id": "p_anastasia", "rating": 1150, "theme": "mate1", "fen": "8/4N1pk/8/8/8/3R4/8/6K1 w - - 0 1", "moves": ["d3h3"], "kind": "mate1", "prompt": "Checkmate in one."},
    {"id": "p_opera", "rating": 1250, "theme": "decoy", "fen": OPERA_FEN, "moves": ["b3b8", "d7b8", "d1d8"], "kind": None, "prompt": "Mate in two (sacrifice!)."},
]
