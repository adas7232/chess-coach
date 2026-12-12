# Chess Coach

[![Python 3](https://img.shields.io/badge/Python-3.x-3776ab?style=for-the-badge)](requirements.txt)
[![Engine](https://img.shields.io/badge/Engine-Stockfish%20%7C%20Built--in-5b47e6?style=for-the-badge)](#features)
[![License: MIT](https://img.shields.io/badge/License-MIT-047857?style=for-the-badge)](LICENSE)

> **A local, kid-friendly interactive chess teacher in Python — structured lessons, adaptive puzzles, Stockfish computer opponents, post-game blunder review, and tournament prep. Runs 100% offline on your machine.**

Nothing leaves the computer. Each player keeps separate XP, streaks, puzzle theme accuracy, game history, and tournament plans in their own `~/.chesscoach/profiles.json`.

---

## Screenshots

### Interactive Curriculum (34 Lessons Across 4 Levels)
![Chess Coach Lessons Grid](docs/screenshots/02-lessons.png)

### Interactive Puzzle & Practice Board
![Chess Coach Puzzle Board](docs/screenshots/03-board.png)

### Multi-Player Welcome Screen
![Chess Coach Welcome Screen](docs/screenshots/01-welcome.png)

---

## Features

- **Placement test:** 8 adaptive puzzles (optionally seeded with an existing USCF rating) set the starting level and recommended lesson.
- **One lesson a day:** 34 structured lessons across 4 levels (Basics, First Tactics, Openings & Endgames, Strategy) with hints, XP, streaks, and badges.
- **Targeted puzzles:** Picks puzzles near the player's current rating, favoring their weakest tactical themes.
- **Play the computer:** 8 difficulty levels (~500 to ~2000 when Stockfish is installed), optional tournament clock, hints, take-back, and automatic post-game review counting blunders and mistakes.
- **Tournament prep:** Enter the tournament date, time control, and rounds to generate a day-by-day study plan from lesson/puzzle/game history, opening reminders, and a tournament-day checklist.

---

## Quick Start

### Any OS (Linux, macOS, Windows)
```bash
git clone https://github.com/adas7232/chess-coach.git
cd chess-coach
python3 -m venv .venv
source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt
python3 server.py
```
Opens automatically in your browser on the first free port starting at `8800`.

### System-Wide Install (Linux Mint)
Installs once to `/opt/chesscoach` (with `stockfish`) and creates Desktop shortcuts while keeping each user's progress isolated in `~/.chesscoach`:
```bash
sudo bash install_mint.sh
# Or specify explicit user accounts for Desktop shortcuts:
sudo bash install_mint.sh alice bob
```

---

## Adding Custom Lessons & Running Tests

Lessons live in `content.py` / `content2.py`, or as a JSON list in `~/.chesscoach/custom_lessons.json` (each lesson has an intro and `move`, `line`, or `quiz` steps).

```bash
python3 tests/validate_content.py
python3 tests/verify_engine.py
```

## Notes

- Ratings are internal estimates from puzzles and computer games, not official USCF ratings.
- Without Stockfish installed, levels 5–8 fall back to the built-in Python engine and play weaker than labeled.

## License

MIT License — see [LICENSE](LICENSE).
