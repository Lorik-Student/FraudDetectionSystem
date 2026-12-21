#!/usr/bin/env bash
set -euo pipefail

usage() {
  echo "Usage: ./scripts/commit_as.sh <lorik|ylljon|sahit> \"<commit message>\"" >&2
  exit 1
}

if [[ $# -lt 2 ]]; then
  usage
fi

author="$1"
shift
message="$*"

if [[ -z "${message// }" ]]; then
  echo "Error: commit message cannot be empty." >&2
  exit 1
fi

case "$author" in
  lorik)
    name="Lorik-Student"
    email="lk73410@ubt-uni.net"
    ;;
  ylljon)
    name="ylljonkr"
    email="yk72823@ubt-uni.net"
    ;;
  sahit)
    name="Sahit"
    email="sh72976@ubt-uni.net"
    ;;
  *)
    echo "Error: unknown author '$author' (expected: lorik, ylljon, sahit)." >&2
    exit 1
    ;;
esac

if git diff --cached --quiet; then
  echo "Error: no staged changes to commit." >&2
  exit 1
fi

while IFS= read -r path; do
  if [[ "$path" =~ (^|/)(\.env|data/raw/.+)$ ]]; then
    echo "Error: forbidden file staged ($path)." >&2
    exit 1
  fi
done < <(git diff --cached --name-only)

# Lorik commits are signed. Other authors remain unsigned.
if [[ "$author" == "lorik" ]]; then
  git -c commit.gpgsign=true -c "user.name=$name" -c "user.email=$email" commit -m "$message"
else
  git -c commit.gpgsign=false -c "user.name=$name" -c "user.email=$email" commit -m "$message"
fi
