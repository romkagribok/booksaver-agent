#!/bin/zsh
# Tells healthchecks.io that BookSaver is healthy (intent 042, FR-8, US-282). Run every five minutes
# by sh.booksaver.liveness-ping.plist. healthchecks.io alerts the owner when pings stop (power,
# network, Colima or Docker down) or when this sends /fail (the container is unhealthy).
# The ping URL is the credential: ~/.config/booksaver/healthchecks-url, mode 600, not in the repo.
set -uo pipefail

url=$(<"$HOME/.config/booksaver/healthchecks-url") || exit 1
health=$(docker inspect -f '{{.State.Health.Status}}' booksaver 2>/dev/null) || health=missing

case "$health" in
  healthy) suffix="" ;;
  starting) exit 0 ;; # a deploy or restart; a container stuck here alerts by missing pings
  *) suffix="/fail" ;;
esac
curl -fsS -m 10 --retry 3 -o /dev/null --data-raw "booksaver container: $health" "$url$suffix"
