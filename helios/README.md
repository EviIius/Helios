# Helios

A **Hermes-inspired lightweight agent framework** — the core ideas of [NousResearch/hermes-agent](https://github.com/NousResearch/hermes-agent) ported into ~1,000 lines of readable Python you can extend.

What it keeps from Hermes:

- **A transparent tool loop** — model replies, tools execute, results return, repeat ([agent.py](helios/agent.py))
- **Persistent curated memory** — agents append durable facts to `MEMORY.md`, injected into every future session ([memory.py](helios/memory.py))
- **Session search** — every message is logged to SQLite FTS5 so agents can search their own past conversations ([memory.py](helios/memory.py))
- **The learning loop** — agents consult skills before working, and distill new skills after non-obvious tasks ([skills.py](helios/skills.py)); skills are agentskills.io-style `SKILL.md` files shared with the real Hermes agent and Claude Code via the repo-level [../skills/](../skills/) directory
- **No model lock-in** — any OpenAI-compatible endpoint (Nous Portal, OpenRouter, OpenAI, Ollama, LM Studio, vLLM) or the Anthropic API ([providers.py](helios/providers.py))
- **Subagents** — the orchestrator (and hermes generalist) can spawn roster agents on self-contained tasks ([agents.py](helios/agents.py))

## Install

```powershell
cd helios
pip install -e .
```

## Configure a model

Set any one of these; the first found wins (override with `--provider` / `HELIOS_PROVIDER`):

| Env var | Provider | Default model |
| --- | --- | --- |
| `HELIOS_API_KEY` + `HELIOS_BASE_URL` | Any OpenAI-compatible endpoint (Ollama, vLLM, …) | `llama3.1` |
| `NOUS_API_KEY` | Nous Portal | `Hermes-4-405B` |
| `OPENROUTER_API_KEY` | OpenRouter | `anthropic/claude-sonnet-4.5` |
| `OPENAI_API_KEY` | OpenAI | `gpt-4o` |
| `ANTHROPIC_API_KEY` | Anthropic | `claude-sonnet-4-5` |

Override the model with `--model` or `HELIOS_MODEL`.

## Run

```powershell
helios --list                               # the roster
helios "summarize what this repo contains"  # one-shot, hermes generalist
helios -a coding "fix the failing test in tests/"
helios -a research "compare sqlite FTS5 vs tantivy for session search"
helios -a orchestrator "audit this repo: code quality, docs accuracy, dependency risk"
helios -a data                              # interactive REPL with a specialist
```

## The roster

| Agent | Job |
| --- | --- |
| `hermes` | Self-improving generalist — all tools, learning loop, can spawn specialists |
| `coding` | Write/edit/debug/test code with run-it-to-prove-it discipline |
| `research` | Multi-source web research with citations and confidence levels |
| `shell` | Terminal-driven systems and ops work, safety-first |
| `data` | Reproducible data analysis via the `python` tool |
| `writer` | Technical writing verified against the actual code |
| `reviewer` | Read-only code review with concrete failure scenarios |
| `orchestrator` | Decomposes missions, spawns specialists, integrates results |

## State

Memory and session logs live in `$HELIOS_HOME` (default: `helios/workspace/`, gitignored):

```text
workspace/
├── MEMORY.md      # curated durable facts, appended via the remember tool
└── sessions.db    # FTS5-indexed transcript of every session
```

Skills live at the repo level in [../skills/](../skills/) (`HELIOS_SKILLS` overrides) so all three agent layers share one learning loop.

## Adding an agent

Add an `AgentSpec` in [helios/agents.py](helios/agents.py): a name, a focused system prompt encoding real expertise, and the minimal tool subset. See [../docs/ADDING_AGENTS.md](../docs/ADDING_AGENTS.md).
