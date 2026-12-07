#!/bin/sh
# Job `e2e:staging`: a few end-to-end checks against the deployed staging, written as a JUnit report
# so GitLab shows them in the pipeline's "Tests" tab. A red e2e does NOT roll staging back: the
# deployment is already done, you read the report.
#
# Exit codes: 0 all checks passed · 1 a check failed · 3 nothing could be judged, because a newer
# pipeline has already replaced this pair on staging (shown as a warning, see allow_failure in .gitlab-ci.yml).
set -u

. scripts/lib.sh

# Every request goes through the gateway, over HTTPS, under the public name: what a visitor does.
HOST="$STAGING_HOST"
page() { site_get "$HOST" /; }
mkdir -p e2e-results
cases=""
total=0
failures=0

run() { # run NAME COMMAND...
  name="$1"; shift
  total=$((total + 1))
  if out="$("$@" 2>&1)"; then
    echo "ok   $name"
    cases="$cases<testcase classname=\"staging\" name=\"$name\"/>"
  else
    echo "FAIL $name: $out"
    failures=$((failures + 1))
    cases="$cases<testcase classname=\"staging\" name=\"$name\"><failure message=\"failed\"/></testcase>"
  fi
}

# The staging.yml of main AS IT IS NOW, not as it was when this pipeline started.
# LATEST_STAGING_YML (a file path) replaces the fetch in tests.
latest_staging_yml() {
  if [ -n "${LATEST_STAGING_YML:-}" ]; then cat "$LATEST_STAGING_YML"; return; fi
  git fetch -q origin main 2>/dev/null && git show FETCH_HEAD:staging.yml 2>/dev/null
}

# True when main now asks for another pair than the one this pipeline deployed.
# Two pushes close together give two pipelines: the second can deploy between this pipeline's
# deployment and its checks. The site then runs the newer pair, and judging the older one is meaningless.
# When the latest file cannot be read, the answer is "not replaced": a failure stays a failure.
replaced_by_newer_pair() {
  latest="$(latest_staging_yml)" || return 1
  latest_front="$(printf '%s\n' "$latest" | sed -n 's/^front:[[:space:]]*//p' | head -n 1)"
  latest_back="$(printf '%s\n' "$latest" | sed -n 's/^back:[[:space:]]*//p' | head -n 1)"
  [ -n "$latest_front" ] && [ -n "$latest_back" ] || return 1
  echo "this pipeline deployed front:${FRONT_TAG:-?} back:${BACK_TAG:-?} · main now asks for front:$latest_front back:$latest_back"
  [ "$latest_front" != "${FRONT_TAG:-?}" ] || [ "$latest_back" != "${BACK_TAG:-?}" ]
}

page_has() { page | grep -q "$1"; }

# The gateway itself: it is the only door, it speaks HTTPS, and it serves nothing under a name it does not know.
http_redirects() {
  [ "$(curl -s -o /dev/null -w '%{http_code} %{redirect_url}' --max-time 15 --resolve "$HOST:80:127.0.0.1" "http://$HOST/")" = "301 https://$HOST/" ]
}
# Asked by address: the certificate is valid for 127.0.0.1, but no site has that name.
unknown_name_refused() {
  [ "$(curl -s -o /dev/null -w '%{http_code}' --max-time 15 --cacert "$GATEWAY_CA_CERT" https://127.0.0.1/)" = 404 ]
}
front_publishes_nothing() { [ -z "$(docker port app-staging-front-1 2>/dev/null)" ]; }
home_answers() { page >/dev/null; }

run "plain HTTP is redirected to HTTPS" http_redirects
run "a request under no known host name gets a 404 from the gateway" unknown_name_refused
run "the front publishes no port of its own" front_publishes_nothing

run "home page answers over HTTPS, certificate signed by the lab authority" home_answers
run "home page shows the staging environment" page_has 'id="environment">staging<'
run "home page shows the front version ${FRONT_TAG:-?}" page_has "id=\"front-version\">${FRONT_TAG:-?}<"
run "home page shows the back version ${BACK_TAG:-?}" page_has "id=\"back-version\">${BACK_TAG:-?}<"
back_up() { body="$(page)" && ! printf '%s' "$body" | grep -q 'id="back-down"'; }
run "back is reachable through the front" back_up
run "home page shows a working database" page_has 'id="database">ok<'

# The counter must go up by one between two views: the visit was really written, then read back.
visits() { page | sed -n 's/.*id="visits">\([0-9][0-9]*\)<.*/\1/p'; }
counts_up() { a="$(visits)"; b="$(visits)"; [ -n "$a" ] && [ "$b" -eq $((a + 1)) ]; }
run "a visit is written to the database and read back" counts_up

# ── Documents: a title and a file go through the front to the back, into the database AND into staging's bucket ──
work="$(mktemp -d)"
trap 'rm -rf "$work"' EXIT
site() { curl -sS --max-time 30 --cacert "$GATEWAY_CA_CERT" --resolve "$HOST:443:127.0.0.1" "$@"; }
DOC_TITLE="e2e check $(date +%s)"
printf 'content of the e2e file, written %s\n' "$(date +%s)" > "$work/first.txt"
printf 'second content of the e2e file\n' > "$work/second.txt"
printf '<?php echo 1;\n' > "$work/run.php"
# The line "<tr data-id=N>" of the row whose title is $1, reduced to N.
doc_id() { page_of_documents | awk -v t="$1" '/<tr data-id=/{row=$0} index($0, t){print row; exit}' | sed -n 's/.*data-id="\([0-9]*\)".*/\1/p'; }
page_of_documents() { site "https://$HOST/documents"; }
upload_result() { site -o /dev/null -w '%{http_code} %{redirect_url}' -F "title=$1" -F "file=@$2;type=${3:-text/plain}" "https://$HOST$4"; }

documents_page() { page_of_documents | grep -q 'id="document-form"'; }
upload_works() { [ "$(upload_result "$DOC_TITLE" "$work/first.txt" text/plain /documents)" = "303 https://$HOST/documents?ok=created" ]; }
listed() { [ -n "$(doc_id "$DOC_TITLE")" ]; }
in_the_bucket() { [ -n "$(s3_keys "$STAGING_S3_USER" "$STAGING_S3_SECRET" "$STAGING_S3_BUCKET")" ]; }
downloads_same() { id="$(doc_id "$DOC_TITLE")"; site "https://$HOST/documents/$id/file" | cmp -s - "$work/first.txt"; }
download_is_attachment() { id="$(doc_id "$DOC_TITLE")"; site -D - -o /dev/null "https://$HOST/documents/$id/file" | grep -i '^content-disposition: attachment' >/dev/null; }
title_changes() {
  id="$(doc_id "$DOC_TITLE")"
  [ "$(site -o /dev/null -w '%{http_code} %{redirect_url}' -F "title=$DOC_TITLE (renamed)" "https://$HOST/documents/$id")" = "303 https://$HOST/documents?ok=updated" ] && [ -n "$(doc_id "$DOC_TITLE (renamed)")" ]
}
file_replaced() {
  id="$(doc_id "$DOC_TITLE (renamed)")"
  before="$(s3_keys "$STAGING_S3_USER" "$STAGING_S3_SECRET" "$STAGING_S3_BUCKET")"
  [ "$(site -o /dev/null -w '%{http_code}' -F "title=$DOC_TITLE (renamed)" -F "file=@$work/second.txt;type=text/plain" "https://$HOST/documents/$id")" = 303 ] || return 1
  site "https://$HOST/documents/$id/file" | cmp -s - "$work/second.txt" || return 1
  # The old file was removed from the bucket: one object per document, never two.
  after="$(s3_keys "$STAGING_S3_USER" "$STAGING_S3_SECRET" "$STAGING_S3_BUCKET")"
  [ "$(printf '%s\n' "$after" | wc -l)" -eq "$(printf '%s\n' "$before" | wc -l)" ]
}
bad_type_refused() { [ "$(upload_result "not allowed" "$work/run.php" application/x-php /documents)" = "303 https://$HOST/documents?error=type_not_allowed" ]; }
empty_title_refused() { [ "$(upload_result "" "$work/first.txt" text/plain /documents)" = "303 https://$HOST/documents?error=title_required" ]; }
deleted() {
  id="$(doc_id "$DOC_TITLE (renamed)")"
  [ "$(site -o /dev/null -w '%{http_code} %{redirect_url}' -X POST "https://$HOST/documents/$id/delete")" = "303 https://$HOST/documents?ok=deleted" ] && [ -z "$(doc_id "$DOC_TITLE")" ]
}
gone_from_bucket() { [ -z "$(s3_keys "$STAGING_S3_USER" "$STAGING_S3_SECRET" "$STAGING_S3_BUCKET")" ]; }

: "${STAGING_S3_SECRET:?variable STAGING_S3_SECRET missing}"
run "documents page answers with its upload form" documents_page
run "a title and a file can be uploaded" upload_works
run "the document appears in the list" listed
run "the file is stored in staging's own bucket" in_the_bucket
run "the file downloads exactly as it was sent" downloads_same
run "a download is an attachment, never displayed by the browser" download_is_attachment
run "the title can be changed" title_changes
run "a new file replaces the old one in the bucket" file_replaced
run "a file type that is not allowed is refused" bad_type_refused
run "a document without a title is refused" empty_title_refused
run "the document can be deleted" deleted
run "its file is gone from the bucket" gone_from_bucket

echo "$total checks, $failures failure(s)"

# A failure only counts if this pair is still the one staging must run.
if [ "$failures" -gt 0 ] && replaced_by_newer_pair; then
  echo "WARNING: a newer pipeline has replaced this pair on staging before these checks ran."
  echo "Nothing is judged here: the checks of that newer pipeline are the ones to read."
  printf '<?xml version="1.0" encoding="UTF-8"?>\n<testsuite name="staging-smoke" tests="1" failures="0" skipped="1"><testcase classname="staging" name="pair replaced by a newer pipeline before the checks ran"><skipped message="front:%s back:%s is no longer the pair of staging.yml"/></testcase></testsuite>\n' \
    "${FRONT_TAG:-?}" "${BACK_TAG:-?}" > e2e-results/junit.xml
  exit 3
fi

printf '<?xml version="1.0" encoding="UTF-8"?>\n<testsuite name="staging-smoke" tests="%s" failures="%s">%s</testsuite>\n' \
  "$total" "$failures" "$cases" > e2e-results/junit.xml

[ "$failures" -eq 0 ]
