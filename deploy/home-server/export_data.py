"""Write a consistent tar of BookSaver's data directory to stdout.

Run inside the production container, so it needs nothing beyond the standard library. Extract
into an empty volume only: extracting over an older copy keeps files production has deleted
since, such as a session a user removed.

    ssh homeserver 'cd /opt/srv/booksaver && docker compose down -v'
    ssh <vps> 'docker exec -i booksaver python -' < deploy/home-server/export_data.py \
      | ssh homeserver 'cd /opt/srv/booksaver && \
          docker compose run --rm --no-deps -T --entrypoint tar booksaver -C /data -xf -'

SQLite goes through the backup API, so the copy is whole while the daemon runs. The process
files and the bind-mounted configuration are left out.
"""

import os
import sqlite3
import sys
import tarfile
import tempfile

SKIP = {
    "booksaver.db",
    "booksaver.db-wal",
    "booksaver.db-shm",
    "booksaver.pid",
    "heartbeat",
    "config.toml",
}


def export(data: str, out) -> None:
    with tempfile.TemporaryDirectory() as tmp:
        copy = os.path.join(tmp, "booksaver.db")
        source = sqlite3.connect(os.path.join(data, "booksaver.db"))
        target = sqlite3.connect(copy)
        try:
            source.backup(target)
        finally:
            target.close()
            source.close()
        os.chmod(copy, 0o600)
        with tarfile.open(fileobj=out, mode="w|") as tar:
            tar.add(copy, arcname="booksaver.db")
            for name in sorted(os.listdir(data)):
                if name not in SKIP:
                    tar.add(os.path.join(data, name), arcname=name)


if __name__ == "__main__":
    export(sys.argv[1] if len(sys.argv) > 1 else "/data", sys.stdout.buffer)
