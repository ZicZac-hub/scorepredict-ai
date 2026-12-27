#!/usr/bin/env bash
# One tag per registered version. A tag that exists is never moved: if it points elsewhere the run fails.
set -euo pipefail
git fetch -q --tags origin
new=()
while read -r tag commit; do
  if at=$(git rev-parse --verify --quiet "refs/tags/$tag^{commit}"); then
    if [ "$at" != "$commit" ]; then echo "::error::$tag points to $at, the register says $commit"; exit 1; fi
  else
    git tag -a "$tag" "$commit" -m "ZicZac Predict AI ${tag#version/}. Manifest: archive/versions/${tag#version/}/manifest.json"
    new+=("refs/tags/$tag")
  fi
done < <(python -m archive_tools.versions --tags)
if [ "${#new[@]}" -gt 0 ]; then git push -q origin "${new[@]}"; fi
echo "${#new[@]} new version tags"
