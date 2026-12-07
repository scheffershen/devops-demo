#!/bin/sh
# Writes this pipeline's image tag on the `front:` line of staging.yml in the deploy repo (branch main).
# Called by the job `staging:bump` (push on dev only). This is the bridge between repos:
# the commit it makes starts the deploy pipeline, which deploys staging.
# Variables: DEPLOY_REPO_TOKEN (never printed), CI_COMMIT_SHORT_SHA, CI_PIPELINE_ID, CI_API_V4_URL, DEPLOY_PROJECT.
set -eu

COMPONENT=front
API="${CI_API_V4_URL:?CI_API_V4_URL missing}"
PROJECT="$(printf '%s' "${DEPLOY_PROJECT:-app-lab/deploy}" | sed 's#/#%2F#g')"
FILE_URL="$API/projects/$PROJECT/repository/files/staging.yml"
: "${DEPLOY_REPO_TOKEN:?DEPLOY_REPO_TOKEN missing}"
: "${CI_COMMIT_SHORT_SHA:?CI_COMMIT_SHORT_SHA missing}"
NEW="sha-$CI_COMMIT_SHORT_SHA"
tmp="$(mktemp -d)"
trap 'rm -rf "$tmp"' EXIT

api() { # api METHOD URL [body.json] : response body in $tmp/out, HTTP code on stdout
  if [ $# -ge 3 ]; then
    curl -sS -o "$tmp/out" -w '%{http_code}' -X "$1" -H "PRIVATE-TOKEN: $DEPLOY_REPO_TOKEN" \
      -H 'Content-Type: application/json' --data @"$3" "$2"
  else
    curl -sS -o "$tmp/out" -w '%{http_code}' -X "$1" -H "PRIVATE-TOKEN: $DEPLOY_REPO_TOKEN" "$2"
  fi
}

attempt=1
while [ "$attempt" -le 3 ]; do
  code="$(api GET "$FILE_URL?ref=main")"
  [ "$code" = 200 ] || { echo "GET staging.yml: HTTP $code" >&2; exit 1; }
  last="$(jq -er '.last_commit_id' "$tmp/out")"
  jq -er '.content' "$tmp/out" | base64 -d > "$tmp/staging.yml"

  grep -qE "^$COMPONENT:" "$tmp/staging.yml" || { echo "line '$COMPONENT:' not found in staging.yml" >&2; exit 1; }
  sed -E "s|^$COMPONENT:.*\$|$COMPONENT: $NEW|" "$tmp/staging.yml" > "$tmp/new.yml"
  if cmp -s "$tmp/staging.yml" "$tmp/new.yml"; then
    echo "staging.yml already up to date ($COMPONENT: $NEW), nothing to do."
    exit 0
  fi

  # last_commit_id = optimistic lock: if the other repo bumped in between, GitLab refuses and we retry on the new file.
  jq -n --rawfile content "$tmp/new.yml" --arg last "$last" \
    --arg msg "chore(staging): $COMPONENT $NEW (auto, pipeline ${CI_PIPELINE_ID:-?})" \
    '{branch: "main", content: $content, commit_message: $msg, last_commit_id: $last}' > "$tmp/body.json"
  code="$(api PUT "$FILE_URL" "$tmp/body.json")"
  case "$code" in
    200|201) echo "staging.yml: $COMPONENT -> $NEW"; exit 0 ;;
    400|409) echo "PUT refused (HTTP $code), try $attempt/3" >&2; attempt=$((attempt + 1)); sleep 2 ;;
    *) echo "PUT staging.yml: HTTP $code" >&2; exit 1 ;;
  esac
done
echo "failed after 3 tries" >&2
exit 1
