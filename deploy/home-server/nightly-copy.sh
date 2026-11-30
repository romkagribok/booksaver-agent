#!/bin/zsh
# Nightly copy of BookSaver's data onto the Mac's own disk, outside the Colima VM (intent 042, FR-7).
# Installed as /opt/srv/booksaver/nightly-copy.sh and run by sh.booksaver.nightly-copy.plist.
# It survives `docker compose down -v` and a broken VM disk; it does not survive the laptop.
set -euo pipefail

dest="$HOME/booksaver-backups"
mkdir -p "$dest"
chmod 700 "$dest"
umask 077

name="$dest/data-$(date -u +%Y%m%dT%H%M%SZ).tar"
trap 'rm -f "$name.partial"' EXIT
docker compose -f /opt/srv/booksaver/compose.yml exec -T booksaver python - \
  < /opt/srv/booksaver/export_data.py > "$name.partial"
tar -tf "$name.partial" booksaver.db > /dev/null # refuse a copy without the database
mv "$name.partial" "$name"

old=("$dest"/data-*.tar(Nom[15,-1])) # newest first; keep 14
(( ${#old} == 0 )) || rm -f -- "${old[@]}"
echo "$(date -u +%FT%TZ) $name $(stat -f %z "$name") bytes"
