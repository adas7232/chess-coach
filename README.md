# Chess Coach

A local, kid-friendly interactive chess teacher in Python (runs on Linux, macOS, or Windows with Python 3). Nothing leaves the computer.

## Features

- **Placement test:** 8 adaptive puzzles (optionally seeded with a USCF rating) set starting level and lesson.
- **Structured lessons:** 34 lessons across 4 levels (piece moves, tactics, openings, endgames, strategy) with an interactive board, hints, XP, streaks, and badges.
- **Targeted puzzles:** Selected near the player's rating, favoring weaker tactical themes.
- **Play the computer:** 8 difficulty levels (~500 to ~2000 when Stockfish is installed), optional tournament clock, hints, take-back, and automatic post-game review counting blunders and mistakes.
- **Tournament prep:** Enter date, time control, and rounds to generate a personalized study plan from lesson, puzzle, and game history plus a tournament-day checklist.

## Quick Start (Any OS)

```bash
python3 -m venv .venv
source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt
python3 server.py
```

Opens in the browser on the first free port starting at `8800`.

## System-Wide Install (Linux Mint)

```bash
sudo bash install_mint.sh
# Or specify explicit user accounts for Desktop shortcuts:
sudo bash install_mint.sh alice bob
```

Installs to `/opt/chesscoach` for all users while keeping each user's profiles and progress isolated in `~/.chesscoach/profiles.json`.

## Adding Custom Lessons & Running Checks

Lessons live in `content.py` / `content2.py`, or as a JSON list in `~/.chesscoach/custom_lessons.json` (each lesson has an intro and `move`, `line`, or `quiz` steps). Validate content and engine tests:

```bash
python3 tests/validate_content.py
python3 tests/verify_engine.py
```

## Notes

- Ratings are internal estimates from puzzles and computer games, not official USCF ratings.
- Without Stockfish installed, levels 5–8 fall back to the built-in engine and play weaker than labeled.

## License

MIT License — see [LICENSE](LICENSE).
