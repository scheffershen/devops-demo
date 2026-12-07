#!/bin/sh
# Job `gateway:apply`: makes the gateway match the repo. The gateway is the only door of the lab:
# every site and every lab VM is reached through it, and none of them publishes a port itself.
#   1. network       : the Docker network the gateway shares with the sites
#   2. certificate   : ONE HTTPS certificate for all host names, signed by the lab's certificate authority
#   3. configuration : written by gateway-render.sh, checked by HAProxy itself before it replaces the current one
#   4. container     : created the first time, recreated only when its published ports change, reloaded otherwise
#   5. check         : asks the gateway like a visitor would
# Safe to run again: a run with nothing new changes nothing, and says so.
set -eu
. scripts/lib.sh

: "${GATEWAY_CA_KEY:?File variable GATEWAY_CA_KEY missing}" "${GATEWAY_CA_CERT:?File variable GATEWAY_CA_CERT missing}"

# Work folder outside the job folder, removed at the end: the private key never lands in an artifact.
work="$(mktemp -d)"
trap 'rm -rf "$work"' EXIT

# vol COMMAND : runs a shell command with the gateway's configuration volume mounted (stdin is passed through).
vol() { docker run --rm -i -u 0 -v "$GATEWAY_VOLUME:$GATEWAY_CONF" --entrypoint sh "$GATEWAY_IMAGE" -c "$1"; }

# ── What the repo asks for ────────────────────────────────────────────────────────────────
hosts="$STAGING_HOST"
ports="80 443 $GATEWAY_STATS_PORT"
for lab in $(labs); do
  hosts="$hosts $(yaml_get "clients/$lab/instance.yml" host)"
  ports="$ports $(yaml_get "clients/$lab/instance.yml" ssh_port)"
done
# The names a certificate is valid for. "localhost" and 127.0.0.1 are there for the checks made by address.
sans=""
for h in $hosts localhost; do sans="${sans}DNS:$h,"; done
sans="${sans}IP:127.0.0.1"
changed=""

title "1/5 network"
if docker network inspect "$GATEWAY_NETWORK" >/dev/null 2>&1; then
  echo "network $GATEWAY_NETWORK: already there"
else
  docker network create "$GATEWAY_NETWORK" >/dev/null
  echo "network $GATEWAY_NETWORK: created"
  changed="$changed network"
fi

title "2/5 certificate"
# A new certificate only when needed: none yet, another list of names, another authority, or close to its end.
vol "sed -n '/BEGIN CERTIFICATE/,/END CERTIFICATE/p' $GATEWAY_CONF/site.pem 2>/dev/null" </dev/null > "$work/current.crt" || true
reason=""
if [ ! -s "$work/current.crt" ]; then
  reason="there is none yet"
elif [ "$(vol "cat $GATEWAY_CONF/site.sans 2>/dev/null" </dev/null)" != "$sans" ]; then
  reason="the list of host names changed"
elif ! openssl verify -CAfile "$GATEWAY_CA_CERT" "$work/current.crt" >/dev/null 2>&1; then
  reason="the current one is not signed by this authority"
elif ! openssl x509 -in "$work/current.crt" -noout -checkend 2592000 >/dev/null; then
  reason="the current one expires in less than 30 days"
fi
if [ -n "$reason" ]; then
  echo "new certificate: $reason"
  # The private key of the SITE is made here and goes to the gateway only. The authority's key signs, nothing more.
  openssl req -new -newkey ec -pkeyopt ec_paramgen_curve:prime256v1 -nodes \
    -keyout "$work/site.key" -out "$work/site.csr" -subj "/CN=$STAGING_HOST" 2>/dev/null
  printf 'subjectAltName=%s\nbasicConstraints=CA:FALSE\nkeyUsage=digitalSignature\nextendedKeyUsage=serverAuth\n' "$sans" > "$work/ext.cnf"
  openssl x509 -req -in "$work/site.csr" -CA "$GATEWAY_CA_CERT" -CAkey "$GATEWAY_CA_KEY" \
    -CAserial "$work/ca.srl" -CAcreateserial -days 365 -sha256 -extfile "$work/ext.cnf" -out "$work/site.crt" 2>/dev/null
  openssl verify -CAfile "$GATEWAY_CA_CERT" "$work/site.crt" >/dev/null
  # HAProxy reads the certificate and its key from one file, readable by its own user only.
  cat "$work/site.crt" "$work/site.key" \
    | vol "umask 077; cat > $GATEWAY_CONF/site.pem.new && chown haproxy:haproxy $GATEWAY_CONF/site.pem.new && mv $GATEWAY_CONF/site.pem.new $GATEWAY_CONF/site.pem"
  printf '%s\n' "$sans" | vol "cat > $GATEWAY_CONF/site.sans"
  changed="$changed certificate"
else
  echo "certificate: kept"
fi
vol "sed -n '/BEGIN CERTIFICATE/,/END CERTIFICATE/p' $GATEWAY_CONF/site.pem" </dev/null \
  | openssl x509 -noout -subject -issuer -enddate -ext subjectAltName

title "3/5 configuration"
sh scripts/gateway-render.sh > "$work/haproxy.cfg"
vol "cat > $GATEWAY_CONF/haproxy.cfg.new" < "$work/haproxy.cfg"
# HAProxy reads the new file without starting. If it refuses it, the gateway keeps its current configuration.
if ! docker run --rm -v "$GATEWAY_VOLUME:$GATEWAY_CONF:ro" "$GATEWAY_IMAGE" haproxy -c -f "$GATEWAY_CONF/haproxy.cfg.new"; then
  vol "rm -f $GATEWAY_CONF/haproxy.cfg.new" </dev/null
  echo "HAProxy refuses this configuration: the gateway keeps the one it has." >&2
  exit 1
fi
if vol "cmp -s $GATEWAY_CONF/haproxy.cfg.new $GATEWAY_CONF/haproxy.cfg" </dev/null; then
  vol "rm -f $GATEWAY_CONF/haproxy.cfg.new" </dev/null
  echo "configuration: unchanged"
else
  vol "mv $GATEWAY_CONF/haproxy.cfg.new $GATEWAY_CONF/haproxy.cfg" </dev/null
  echo "configuration: replaced"
  changed="$changed configuration"
fi

title "4/5 container"
state="$(docker inspect -f '{{.State.Running}}|{{.Config.Image}}|{{index .Config.Labels "app.gateway.ports"}}' "$GATEWAY_NAME" 2>/dev/null)" || state=missing
case "$state" in
  "true|$GATEWAY_IMAGE|$ports")
    if [ -n "$changed" ]; then
      # A reload, not a restart: connections already open (an SSH session of a deployment) are not cut.
      docker kill -s HUP "$GATEWAY_NAME" >/dev/null
      echo "$GATEWAY_NAME: reloaded"
    else
      echo "$GATEWAY_NAME: running, nothing to reload"
    fi
    ;;
  *)
    # The ports a container publishes are fixed when it is created: a new SSH port means a new container.
    [ "$state" = missing ] || { echo "replacing $GATEWAY_NAME (was: $state)"; docker rm -f "$GATEWAY_NAME" >/dev/null; }
    publish=""
    for p in $ports; do publish="$publish -p 127.0.0.1:$p:$p"; done
    # shellcheck disable=SC2086
    docker run -d --name "$GATEWAY_NAME" --restart unless-stopped --network "$GATEWAY_NETWORK" \
      --label "app.gateway.ports=$ports" $publish \
      -v "$GATEWAY_VOLUME:$GATEWAY_CONF:ro" "$GATEWAY_IMAGE" >/dev/null
    echo "$GATEWAY_NAME: created, ports $ports"
    changed="$changed container"
    ;;
esac

title "5/5 check"
# Asked by address: no site has that name, so the right answer is the gateway's own 404, over a valid HTTPS.
i=0
until code="$(curl -s -o /dev/null -w '%{http_code}' --max-time 5 --cacert "$GATEWAY_CA_CERT" https://127.0.0.1/)" && [ "$code" = 404 ]; do
  i=$((i + 1))
  if [ "$i" -ge 15 ]; then
    echo "the gateway does not answer over HTTPS after 30s (last status: ${code:-none})" >&2
    docker logs --tail 20 "$GATEWAY_NAME" >&2 || true
    exit 1
  fi
  sleep 2
done
echo "HTTPS answers, certificate accepted with the lab's authority"
redirect="$(curl -s -o /dev/null -w '%{http_code} %{redirect_url}' --max-time 5 --resolve "$STAGING_HOST:80:127.0.0.1" "http://$STAGING_HOST/")"
[ "$redirect" = "301 https://$STAGING_HOST/" ] || { echo "plain HTTP is not redirected to HTTPS (got: $redirect)" >&2; exit 1; }
echo "plain HTTP is redirected to HTTPS"
# Every host name must be a known route. 503 is fine here: the route exists, the site behind it is not up yet.
# A reload takes a moment: a name the gateway does not know yet is asked again for a few seconds.
for h in $hosts; do
  i=0
  until code="$(site_code "$h" /versions)" && { [ "$code" = 200 ] || [ "$code" = 503 ]; }; do
    i=$((i + 1))
    [ "$i" -lt 10 ] || { echo "https://$h : no route (status $code)" >&2; exit 1; }
    sleep 2
  done
  if [ "$code" = 200 ]; then echo "https://$h : routed, site up"; else echo "https://$h : routed, the site behind it is not up yet"; fi
done

echo
if [ -n "$changed" ]; then echo "Changed:$changed"; else echo "Nothing changed."; fi
echo "Status page: http://localhost:$GATEWAY_STATS_PORT"
