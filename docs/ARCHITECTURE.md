# Architecture

## The idea

This repository treats "an agent" as three separable things — **a runtime** (the loop executing tools), **a definition** (the prompt + tool grant that makes it a specialist), and **accumulated experience** (skills and memory). Hermes-agent's core insight is that the third one is what makes agents improve; this repo builds all three layers around that insight.

```text
┌──────────────────────────────────────────────────────────────┐
│                    Shared experience layer                   │
│   skills/  (agentskills.io SKILL.md — one learning loop)     │
│   hermes/memory/MEMORY.md  (curated durable facts)           │
└───────▲──────────────────▲───────────────────▲───────────────┘
        │                  │                   │
┌───────┴───────┐  ┌───────┴────────┐  ┌───────┴───────────────┐
│  Claude Code  │  │     Helios     │  │   hermes-agent        │
│  36 subagents │  │  8 py agents   │  │   (NousResearch)      │
│  .claude/     │  │  helios/       │  │   installed via       │
│  agents/*.md  │  │                │  │   hermes/setup.*      │
│               │  │  runtime:      │  │                       │
│  runtime:     │  │  agent.py loop │  │  runtime: its own     │
│  Claude Code  │  │  + providers   │  │  (6 terminal backends,│
│  itself       │  │  + FTS5 memory │  │   messaging gateways) │
└───────────────┘  └────────────────┘  └───────────────────────┘
```

## Layer 1 — Claude Code subagents ([.claude/agents/](../.claude/agents/))

Markdown definitions riding on Claude Code's own runtime. Each file is frontmatter (`name`, `description` for auto-delegation, minimal `tools` grant, `model`) plus a system prompt engineered to encode *expertise* — priority orders, named pitfalls, verification discipline, output contracts — not job descriptions.

Design rules the fleet follows:

- **Verification is identity**: every agent proves its work (runs tests, traces code paths, cites `file:line`) rather than asserting it.
- **Minimal tool grants**: reviewers and auditors get no write tools; that constraint is enforcement, not decoration.
- **Distinct territories**: each agent's description states its triggers; `agent-smith` checks overlap before minting new agents.
- Subagents can't spawn subagents, so `orchestrator` produces *dispatch plans* the main session executes.

## Layer 2 — Helios ([helios/](../helios/))

A ~1,000-line Python port of the Hermes architecture, for when you need agents as *code*: scriptable, embeddable, provider-agnostic.

| Module | Responsibility |
| --- | --- |
| `providers.py` | Normalizes OpenAI-compatible endpoints and the Anthropic API behind one `Reply` type; env-driven selection, no lock-in |
| `tools.py` | Tool = schema + function; `builtin_tools(ctx)` yields terminal, python, file, search, web, memory, and skill tools |
| `memory.py` | `MEMORY.md` (curated facts, prompt-injected) + `sessions.db` (FTS5 over every message ever) |
| `skills.py` | Reads/writes the shared `skills/` directory; powers `use_skill`/`create_skill` |
| `agent.py` | The loop: system prompt assembly (spec + env + memory + skill roster + learning nudge) → chat → execute tool calls → repeat |
| `agents.py` | The roster (`AgentSpec`s) and `build_agent`, which wires in `spawn_agent` with a nesting cap |
| `cli.py` | One-shot and REPL front door |

The Hermes learning loop is implemented literally: agents see their skill roster in the system prompt, are nudged to `use_skill` before re-deriving procedures and to `create_skill`/`remember` before finishing, and can `search_sessions` to recall past work.

## Layer 3 — hermes-agent ([hermes/](../hermes/))

The real thing, for always-on use: messaging gateways, 40+ tools, six execution backends, autonomous skill creation. Integrated by installation scripts rather than vendoring (the source history is ~450 MB; `setup.* --source` shallow-clones to gitignored `vendor/` when you want the code). The integration contract is the shared experience layer: point Hermes's skills at [skills/](../skills/) and seed its memory from [hermes/memory/MEMORY.md](../hermes/memory/MEMORY.md).

## Why skills are the seam

A skill is the portable unit of "what we learned": plain markdown with `name`/`description` frontmatter (the agentskills.io convention). All three runtimes can read it, two can write it autonomously, and git versions it. Runtimes will come and go; the distilled procedures compound.
