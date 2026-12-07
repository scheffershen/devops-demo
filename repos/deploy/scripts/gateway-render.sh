#!/bin/sh
# Prints the HAProxy configuration of the gateway, built from STAGING_HOST and clients/*/instance.yml.
# One site = one host name; one lab VM = one SSH port. Adding a lab adds its two routes by itself.
# Nothing is ever typed on the gateway: this output is the only source of its configuration.
set -eu
. scripts/lib.sh

cat <<EOF
# Written by scripts/gateway-render.sh. Do not edit on the gateway: the next pipeline overwrites it.

global
    log stdout format raw local0 info

defaults
    log global
    timeout connect 2s
    timeout client 60s
    timeout server 60s
    # A copy of a site that disappears (stopped, or removed by autoscale.py) must stop getting requests fast:
    # every copy is checked each second, and counted down after 2 failed checks (up again after 2 good ones).
    default-server inter 1s fall 2 rise 2
    # A request whose connection to a copy fails is sent to another copy instead, up to twice.
    option redispatch
    retries 2

# The sites are other containers on the Docker network $GATEWAY_NETWORK. Their address is asked to Docker's DNS
# again and again: a container recreated by a deployment comes back with another address.
resolvers docker
    nameserver dns 127.0.0.11:53
    resolve_retries 3
    timeout resolve 1s
    timeout retry 1s
    hold valid 5s

# ── Web: plain HTTP is only a signpost to HTTPS ─────────────────────────────────────────────
frontend http
    mode http
    bind :80
    option httplog
    http-request redirect scheme https code 301

# HTTPS ends here: the gateway holds the certificate, the sites behind it speak plain HTTP on a private network.
frontend https
    mode http
    bind :443 ssl crt $GATEWAY_CONF/site.pem alpn h2,http/1.1
    option httplog
    option forwardfor
    http-request set-header X-Forwarded-Proto https
    # The host name asked by the visitor chooses the site.
    use_backend staging if { req.hdr(host),host_only -i $STAGING_HOST }
EOF

for lab in $(labs); do
  host="$(yaml_get "clients/$lab/instance.yml" host)"
  echo "    use_backend lab-$lab if { req.hdr(host),host_only -i $host }"
done

cat <<EOF
    default_backend no-site

# Any other name: a plain 404, so nothing is served by accident.
backend no-site
    mode http
    http-request return status 404 content-type "text/plain" string "No site is published under this name.\n"

# "server-template front $GATEWAY_SLOTS" = up to $GATEWAY_SLOTS servers front1, front2…, filled with every copy that
# Docker's DNS returns for the site's name; requests are spread over them in turn (balance roundrobin). A slot with no
# copy shows as "MAINT" on the status page. A site can run several copies of its front and the gateway follows.
# "check" = the gateway knocks on each copy every second; a copy that does not answer gets no request; a site with
# no copy that answers gets a 503, not a hang.
# "init-addr none" = the gateway starts even when a site is not there yet.
# "retry-on": a failed connection, or a copy that closes without answering, makes the gateway try another copy;
# "disable-l7-retry" keeps that second try to GET and HEAD, which are safe to send twice (a form is never sent twice).
backend staging
    mode http
    balance roundrobin
    retry-on conn-failure empty-response
    http-request disable-l7-retry unless METH_GET
    server-template front $GATEWAY_SLOTS app-staging-front:3000 check resolvers docker init-addr none
EOF

for lab in $(labs); do
  cat <<EOF

backend lab-$lab
    mode http
    balance roundrobin
    retry-on conn-failure empty-response
    http-request disable-l7-retry unless METH_GET
    server-template front $GATEWAY_SLOTS app-prod-$lab-front:3000 check resolvers docker init-addr none
EOF
done

cat <<EOF

# ── SSH: one port of the gateway per lab VM (the VMs publish nothing themselves) ──────────────
# Raw TCP: the gateway forwards the bytes and cannot read them. Long timeouts, because a deployment
# keeps its SSH connection silent while a long task runs.
EOF

for lab in $(labs); do
  port="$(yaml_get "clients/$lab/instance.yml" ssh_port)"
  cat <<EOF
listen ssh-$lab
    mode tcp
    bind :$port
    option tcplog
    timeout client 1h
    timeout server 1h
    server vm app-$lab-vm:22 resolvers docker init-addr none

EOF
done

cat <<EOF
# ── Status page, read-only: which sites are up, how many requests, since when ────────────────
frontend stats
    mode http
    bind :$GATEWAY_STATS_PORT
    stats enable
    stats uri /
    stats refresh 5s
    stats show-legends
EOF
