---
name: git-commit
description: >-
  Guide frequent, balanced, atomic Git commits with verification and secret checks.
  Use when staging, reviewing, or committing changes in this repository.
---

# Git Commit Checklist

Keep commits small and frequent. Each commit should contain one complete,
reviewable unit of change.

## Steps

1. Inspect `git status` and `git diff` (and `git diff --staged` if already staged).
2. Keep the commit focused: stage only files for this unit; avoid blind `git add .`.
   Never stage secrets (`.env`, tokens, credentials), `data/raw/`, or personal
   local AI overrides (`*.local.*`).
3. Run relevant checks from `.agents/skills/verify-changes/SKILL.md`. Do not
   commit a unit with failing checks unless the user explicitly requests it.
4. Write a concise, imperative message for the unit (for example,
   `Add transaction validation`).
5. Make commits frequent and small. Keep each commit to one complete,
   reviewable concern, even when that means more commits than a broad feature
   grouping.
6. Balance commit authorships across the team. Before each commit, check
   `git shortlog -sn --all` and assign the commit to the teammate with the
   fewest commits, using the repository script. This is a commit-attribution
   rule; it is separate from task ownership and should not determine who wrote
   the code. Do not ask the user to choose an author.
   - Invoke `./scripts/commit_as.sh <lorik|ylljon|sahit> "<message>"` only for
     that next commit. The script sets canonical identities `Lorik-Student`,
     `ylljonkr`, and `Sahit` without changing `.git/config`.
   - Sign a commit only when this machine has a usable signing key matching
     the selected author. If no matching key is available, commit unsigned
     and report that fallback; never force signing.
   - Never rewrite history to rebalance author counts, amend pushed commits,
     or create commits from an automatic Git hook.
   - Do not add `Co-authored-by` trailers.
7. Commit all changes made so far unless an exception listed below applies.
   - Never stage `.env`, `.env.*` secrets, `data/raw/`, or personal local AI
     overrides such as `*.local.*`.
   - `.env.example` is expected and may be committed.
   - Leave unrelated untracked directories untouched unless they are part of
     the changes being committed and contain no excluded content.
7. Commit only when the user has asked for or approved committing. Make a
   commit after each verified unit rather than accumulating unrelated work.

## Verify

- Before committing, inspect `git diff --cached` and confirm only intended files
  are staged.
- After committing, `git log -1 --stat` should show the intended unit and a
  clear message; `git status --short` should show only expected remaining work.
