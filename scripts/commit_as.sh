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

while IFS=$'\t' read -r status path extra; do
  if [[ "$status" == D* || "$status" == R* ]]; then
    continue
  fi
  if [[ "$path" =~ (^|/)(\.env|data/raw/.+)($|/) ]] || \
     [[ "$path" =~ (^|/)(\.21st|\.agents|docs/ai|\.claude|\.github|\.cursor)(/|$) ]] || \
     [[ "$path" == AGENTS.md || "$path" == CLAUDE.md || "$path" == *.local.* ]]; then
    echo "Error: forbidden file staged ($path)" >&2
    exit 1
  fi
done < <(git diff --cached --name-status --)

# Sign only when this machine has a signing key matching the selected author.
format="$(git config --get gpg.format || true)"
signing_key="$(git config --get user.signingkey || true)"
can_sign=false

if [[ "$format" == "ssh" ]]; then
  if [[ -n "$signing_key" && -f "${signing_key/#\~/$HOME}" ]]; then
    can_sign=true
  fi
elif [[ -n "$signing_key" ]]; then
  if gpg --list-secret-keys --with-colons "$signing_key" 2>/dev/null | grep -q '^sec:'; then
    can_sign=true
  fi
else
  if gpg --list-secret-keys --with-colons "$email" 2>/dev/null | grep -q '^sec:'; then
    can_sign=true
  fi
fi

if [[ "$can_sign" == true ]]; then
  git -c commit.gpgsign=true -c "user.name=$name" -c "user.email=$email" commit -m "$message"
else
  echo "No signing key found for $name <$email>; committing unsigned."
  git -c commit.gpgsign=false -c "user.name=$name" -c "user.email=$email" commit -m "$message"
fi
