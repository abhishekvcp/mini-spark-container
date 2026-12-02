#!/usr/bin/env bash
# Downloads Maven artifacts into the current folder and verifies each one.
#
# Input (stdin): one artifact per line, "<repository path> <sha256>", e.g.
#   io/delta/delta-storage/3.2.0/delta-storage-3.2.0.jar 58aab63e...
#
# Each file is tried from every repository in MAVEN_REPOS, in order, until one
# copy matches its pinned SHA-256. A source that is down, rate-limited (HTTP 429)
# or serves different bytes is skipped. Because the checksum is pinned, a
# fallback mirror can never change what ends up in the image.
set -euo pipefail

MAVEN_REPOS="${MAVEN_REPOS:-https://repo1.maven.org/maven2 https://maven-central.storage-download.googleapis.com/maven2}"

while read -r path sha; do
  [[ -z "${path:-}" || "$path" == \#* ]] && continue
  file="$(basename "$path")"
  ok=""
  for repo in $MAVEN_REPOS; do
    if curl -fsSL --retry 3 --retry-delay 15 --retry-all-errors -o "$file" "$repo/$path" \
       && echo "$sha  $file" | sha256sum -c --quiet -; then
      echo "$file: OK (from $repo)"
      ok=1
      break
    fi
    echo "$file: not usable from $repo, trying the next source" >&2
    rm -f "$file"
  done
  if [[ -z "$ok" ]]; then
    echo "$file: no source returned a copy matching the pinned SHA-256" >&2
    exit 1
  fi
done
