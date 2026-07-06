---
name: repo-onboarding
description: Rapidly map an unfamiliar repository — entry points, architecture, load-bearing abstractions, and landmines — in a fixed sequence that works on any codebase. Use when starting work in a new or unfamiliar repo.
---

# repo-onboarding

## The 20-minute map

1. **Manifests first** (2 min): package.json / pyproject.toml / go.mod / Cargo.toml — name, dependencies, and the `scripts`/tasks reveal how it's built, tested, and run.
2. **Entry points** (3 min): main functions, route registration, CLI definitions, `if __name__`, exported bins. Grep for `main(`, `app.`, `router`, `cmd/`.
3. **One full trace** (8 min): pick the most representative flow (an HTTP request, a CLI invocation) and follow it end-to-end: entry → routing → logic → persistence → response. This single trace teaches more than an hour of browsing.
4. **Load-bearing abstractions** (4 min): the 5–10 types/modules everything imports. Verify centrality by grep-counting usage, not by guessing from names.
5. **Boundaries** (3 min): env vars and config files, external services called, databases, queues — where this system touches the world is where surprises live.

## Landmine checklist

- Two ways of doing the same thing = a migration frozen mid-flight; find out which direction is current before adding a third.
- Directories named `utils`, `common`, `helpers` hide the real coupling — check what in them is actually shared.
- Read the test setup/fixtures: they encode the environmental assumptions nobody documented.
- `git log --format= --name-only | sort | uniq -c | sort -rn | head -20` — the churn hotspots are where the bugs and the tribal knowledge both live.

## Output

Write the map down (architecture paragraph, key files with paths, run/test commands, landmines) — an unwritten map evaporates by tomorrow.
