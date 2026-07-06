---
name: git-commit-pro
description: Produce clean, reviewable git commits — atomic staging, convention-matching messages, and pre-commit verification. Use when committing work or cleaning up a messy working tree.
---

# git-commit-pro

A procedure for turning a working tree into clean, reviewable commits.

## Procedure

1. **Survey before staging**: `git status` and `git diff` the full tree. Identify how many logical changes are mixed together — each gets its own commit.
2. **Learn the house style**: `git log --oneline -15` for subject conventions (imperative? conventional-commits `feat:`/`fix:`? ticket prefixes?). Match what you find; never impose a foreign convention.
3. **Stage atomically**: `git add -p` (or per-file adds) to split unrelated changes. A commit that mixes a bug fix with a refactor will be reverted badly one day.
4. **Write the message for the future reader**:
   - Subject: imperative, ≤72 chars, captures *why* over *what* when both can't fit.
   - Body: the motivation and any non-obvious decision. Skip it only when the subject truly says everything.
5. **Verify before committing**: run the repo's quick checks (lint/tests touching changed files). A broken commit poisons `git bisect` forever.
6. **Review the result**: `git show --stat HEAD` — confirm nothing unintended (debug prints, local config, secrets) rode along.

## Pitfalls learned

- `git add .` is how secrets and `node_modules` get committed — stage consciously.
- Amending pushed commits rewrites shared history; prefer a new commit once anything is pushed.
- Windows: watch for CRLF churn inflating diffs — if the diff is all line-endings, fix `.gitattributes` first, don't commit the churn.
- Commit messages that say "fix bug" force archaeology later; say *which* bug and *why this fix*.
