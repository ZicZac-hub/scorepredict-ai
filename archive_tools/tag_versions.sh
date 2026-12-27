#!/usr/bin/env bash
# One tag per registered version. A tag that exists is never moved: if it points elsewhere the run fails.
#
# GitHub does not let an automation token tag a commit whose workflow files differ from today's. Those versions are
# still safe (the register holds their commit, which is part of main) but their tag has to be made by the owner once.
# The run reports them and goes on: a missing label must never stop the archive itself.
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
if [ "${#new[@]}" -eq 0 ]; then echo "Every version has its tag"; exit 0; fi
git push -q origin "${new[@]}" || true
on_github=$(git ls-remote --tags origin 'refs/tags/version/*')
missing=()
for ref in "${new[@]}"; do
  if ! grep -q "$ref$" <<< "$on_github"; then
    missing+=("${ref#refs/tags/version/}")
    git tag -d "${ref#refs/tags/}" > /dev/null          # so the storage report counts only tags GitHub has
  fi
done
echo "$(( ${#new[@]} - ${#missing[@]} )) new version tags"
if [ "${#missing[@]}" -gt 0 ]; then echo "::warning::GitHub did not accept a tag for: ${missing[*]}. See HISTORY_ARCHIVE.md, 'Tags GitHub refused'."; fi
