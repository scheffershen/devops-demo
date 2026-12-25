#!/bin/sh
# Run on a VM that leaves (ansible/drain.yml), once its firewall refuses new connections from pfSense.
#   drain-wait.sh GATEWAY_IP [CONNECTIONS] [SECOND]
# Waits FIRST seconds, so that pfSense has knocked three times without an answer and sends no new visitor; then until no
# connection from pfSense to the fronts' ports is open, for 60 seconds in all. Prints what is left:
#   0 open connections after 14 s
# CONNECTIONS is the kernel's own list of connections. SECOND is the length of one second: 0 in the tests.
set -eu

GATEWAY="${1:?usage: drain-wait.sh GATEWAY_IP}"
CONNECTIONS="${2:-/proc/net/nf_conntrack}"
SECOND="${3:-1}"
FIRST=10
MOST=60

# One line per connection: … ESTABLISHED src=<pfSense> dst=<this VM> sport=… dport=3000 src=<the answer's way>…
open_connections() {
  awk -v gateway="src=$GATEWAY" '
    / ESTABLISHED / {
      from = port = ""
      for (i = 1; i <= NF; i++) {
        if (from == "" && $i ~ /^src=/) from = $i
        if (port == "" && $i ~ /^dport=/) port = $i
      }
      if (from == gateway && port ~ /^dport=300[0-3]$/) n++
    }
    END { print n + 0 }' "$CONNECTIONS"
}

if [ ! -r "$CONNECTIONS" ]; then
  # A kernel without that list: nothing to count, so the whole time is given.
  sleep "$((MOST * SECOND))"
  echo "open connections not counted, after $MOST s"
  exit 0
fi

waited=$FIRST
sleep "$((FIRST * SECOND))"
while left="$(open_connections)" && [ "$left" -gt 0 ] && [ "$waited" -lt "$MOST" ]; do
  sleep "$((2 * SECOND))"
  waited=$((waited + 2))
done
echo "$left open connections after $waited s"
