#!/bin/sh
# Job `release:record`: gives a name to the pair staging has just proved, by proposing the file releases/<version>.yml.
# Manual, after a green e2e:staging. Launch it with the variable RELEASE (Run job with variables), for example 1.2.0.
#   - without RELEASE: explains what to do and ends as a warning (code 3): a click by mistake does nothing;
#   - with RELEASE: creates the branch release-<version> with the new file, and opens a merge request to main.
# The file reaches main only when a person merges: `validate` runs on the merge request first, as for any change.
# FRONT_TAG / BACK_TAG come from the dotenv report of `prepare`: the very pair this pipeline deployed and tested.
# Variables: DEPLOY_REPO_TOKEN (the pipeline bot's token, never printed), CI_API_V4_URL, CI_PROJECT_ID.
set -eu

: "${FRONT_TAG:?FRONT_TAG missing (job prepare)}" "${BACK_TAG:?BACK_TAG missing (job prepare)}"
if [ -z "${RELEASE:-}" ]; then
  echo "Nothing recorded. To name the pair front:$FRONT_TAG back:$BACK_TAG, launch this job again with the variable"
  echo "RELEASE=<version> (Run job with variables), for example RELEASE=1.2.0."
  exit 3
fi
printf '%s' "$RELEASE" | grep -Eq '^[0-9]+\.[0-9]+\.[0-9]+$' || { echo "RELEASE '$RELEASE' is not a version like 1.2.0" >&2; exit 1; }
[ ! -f "releases/$RELEASE.yml" ] || { echo "releases/$RELEASE.yml exists already: a release never changes, choose another number" >&2; exit 1; }
: "${DEPLOY_REPO_TOKEN:?variable DEPLOY_REPO_TOKEN missing}"

API="$CI_API_V4_URL/projects/$CI_PROJECT_ID"
BRANCH="release-$RELEASE"
tmp="$(mktemp -d)"
trap 'rm -rf "$tmp"' EXIT

api() { # api URL body.json : response body in $tmp/out, HTTP code on stdout
  curl -sS -o "$tmp/out" -w '%{http_code}' -X POST -H "PRIVATE-TOKEN: $DEPLOY_REPO_TOKEN" \
    -H 'Content-Type: application/json' --data @"$2" "$1"
}

printf '# Release %s: the pair validated together on staging by deploy pipeline %s. A release never changes once written.\nfront: %s\nback: %s\n' \
  "$RELEASE" "${CI_PIPELINE_ID:-?}" "$FRONT_TAG" "$BACK_TAG" > "$tmp/release.yml"
cat "$tmp/release.yml"

# One commit on a new branch cut from main, holding the one new file.
jq -n --rawfile content "$tmp/release.yml" --arg branch "$BRANCH" --arg path "releases/$RELEASE.yml" \
  --arg msg "release: $RELEASE (front $FRONT_TAG, back $BACK_TAG)" \
  '{branch: $branch, start_branch: "main", commit_message: $msg, actions: [{action: "create", file_path: $path, content: $content}]}' \
  > "$tmp/commit.json"
code="$(api "$API/repository/commits" "$tmp/commit.json")"
[ "$code" = 201 ] || { echo "creating the branch $BRANCH failed (HTTP $code): $(cat "$tmp/out")" >&2; exit 1; }

jq -n --arg branch "$BRANCH" --arg title "release: $RELEASE" \
  --arg desc "Pair validated on staging by pipeline ${CI_PIPELINE_ID:-?}: front \`$FRONT_TAG\`, back \`$BACK_TAG\`. To ship it to a lab afterwards: set \`release: $RELEASE\` in its \`instance.yml\`, then click its \`lancer\` button." \
  '{source_branch: $branch, target_branch: "main", title: $title, description: $desc, remove_source_branch: true}' > "$tmp/mr.json"
code="$(api "$API/merge_requests" "$tmp/mr.json")"
[ "$code" = 201 ] || { echo "opening the merge request failed (HTTP $code): $(cat "$tmp/out")" >&2; exit 1; }
echo "Merge request opened: $(jq -r '.web_url' "$tmp/out")"
echo "Merge it once its pipeline is green: releases/$RELEASE.yml then exists on main."
