---
name: changelog-writer
description: Generate an accurate changelog and human release notes from git history between two refs. Use when cutting a release or summarizing what shipped.
---

# changelog-writer

## Procedure

1. **Collect**: `git log <last-tag>..HEAD --oneline --no-merges` for the raw list; `git diff <last-tag>..HEAD --stat` for the shape of the change.
2. **Verify claims**: commit messages lie — for anything user-facing or ambiguous, read the actual diff (`git show <hash>`) before describing it.
3. **Classify** every change: Breaking / Added / Changed / Fixed / Internal. The classification drives the semver bump: breaking→major, added→minor, fixed→patch.
4. **Write two artifacts**:
   - **CHANGELOG.md entry** (keep-a-changelog format): complete, categorized, terse, each entry referencing its commit/PR.
   - **Release notes** for humans: lead with what users can now do; breaking changes and required migrations FIRST with before/after examples; notable fixes; no internal noise.
5. **Cross-check versions**: grep the repo for the old version string — manifests, docs, and constants files all drift.

## Pitfalls learned

- Merge commits and revert pairs cancel out — filter reverted work or the changelog announces features that don't exist.
- "Fixed a bug" entries are useless; say the symptom that's gone: "Fixed crash when saving with an empty title".
- Internal refactors don't belong in user release notes even when they were most of the work.
