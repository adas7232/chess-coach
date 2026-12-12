#!/usr/bin/env bash
# System-wide Chess Coach installer for Linux Mint. Run: sudo bash install_mint.sh [user1 user2 ...]
# Installs once to /opt/chesscoach for every user. Each user keeps their own
# players and progress in their own home folder (~/.chesscoach).
set -e
if [ "$(id -u)" -ne 0 ]; then echo "Run with sudo: sudo bash install_mint.sh"; exit 1; fi
SRC="$(cd "$(dirname "$0")" && pwd)"
DEST=/opt/chesscoach
USERS="${*:-${SUDO_USER:-$USER}}"

apt update
apt install -y python3 python3-venv python3-pip stockfish

pkill -f /opt/chesscoach/server.py 2>/dev/null || true   # stop old Chess Coach copies (frees ports)
mkdir -p "$DEST"
cp -r "$SRC"/server.py "$SRC"/engine.py "$SRC"/coach.py "$SRC"/content.py "$SRC"/content2.py "$SRC"/static "$SRC"/tests "$SRC"/README.md "$DEST"/
python3 -m venv "$DEST/.venv"
"$DEST/.venv/bin/pip" install --upgrade pip chess

cat > /usr/local/bin/chesscoach <<EOF
#!/usr/bin/env bash
exec $DEST/.venv/bin/python $DEST/server.py "\$@"
EOF
chmod 755 /usr/local/bin/chesscoach

cat > /usr/share/applications/chesscoach.desktop <<EOF
[Desktop Entry]
Type=Application
Name=Chess Coach
Comment=Daily chess lessons and games
Exec=/usr/local/bin/chesscoach
Icon=applications-games
Terminal=false
Categories=Game;BoardGame;
EOF
chmod 644 /usr/share/applications/chesscoach.desktop

# Everyone can read and run it; nobody but root can change it.
chown -R root:root "$DEST"
chmod -R a+rX "$DEST"

# Desktop shortcut for the named users (only if the account exists).
for u in $USERS; do
  if id "$u" >/dev/null 2>&1; then
    d="$(getent passwd "$u" | cut -d: -f6)/Desktop"
    mkdir -p "$d"
    cp /usr/share/applications/chesscoach.desktop "$d/"
    chown "$u":"$u" "$d/chesscoach.desktop"
    chmod 755 "$d/chesscoach.desktop"
    echo "Shortcut added for $u"
  else
    echo "WARNING: user $u not found, skipped"
  fi
done
echo "Done. Each user starts Chess Coach from the menu or the Desktop icon."
