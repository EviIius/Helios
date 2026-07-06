# He — The Agent Repository

**A robust, batteries-included repository of AI agents for every kind of task** — inspired by and integrated with [NousResearch/hermes-agent](https://github.com/NousResearch/hermes-agent).

`He` collects agents at three layers, so there is an agent for every environment you work in:

| Layer | Where | What |
| --- | --- | --- |
| **Claude Code subagents** | [.claude/agents/](.claude/agents/) | 36 specialized subagents (code review, security, data, research, ops, meta-agents…) available instantly inside Claude Code in this repo |
| **Helios** | [helios/](helios/) | A Hermes-inspired Python agent framework: tool-calling loop, persistent memory with FTS session search, skill learning loop, multi-provider (OpenRouter / Nous Portal / OpenAI / Anthropic / local), plus 7 runnable agents and an orchestrator |
| **Hermes integration** | [hermes/](hermes/) | Setup scripts, configuration, and shared skills to run the real NousResearch Hermes agent side-by-side with everything here |
| **Shared skills** | [skills/](skills/) | [agentskills.io](https://agentskills.io)-compatible `SKILL.md` skills usable by Hermes, Helios, and Claude Code alike |

## Quick start

### 1. Claude Code subagents (zero setup)

Open this repo in Claude Code. All agents in [.claude/agents/](.claude/agents/) are immediately available — Claude will auto-delegate to them, or ask explicitly:

```text
> Use the security-auditor agent to review the auth module
> Use the deep-researcher agent to compare vector databases
> Use agent-smith to create a new agent for GraphQL schema design
```

Browse the full fleet in the [Agent Catalog](docs/AGENT_CATALOG.md).

### 2. Helios (Python agents, Hermes-style)

```powershell
cd helios
pip install -e .
$env:OPENROUTER_API_KEY = "sk-or-..."   # or OPENAI_API_KEY / ANTHROPIC_API_KEY / NOUS_API_KEY
python -m helios --agent coding "add a retry decorator to utils.py"
python -m helios --agent research "state of open-weights LLMs in 2026"
python -m helios --list          # list all agents
python -m helios                 # interactive REPL with the hermes generalist
```

Helios ports the core Hermes ideas — the tool loop, persistent `MEMORY.md`, full-text search over past sessions, and the **learning loop** (agents create and improve skills from experience) — into a small, readable codebase you can extend.

### 3. The real Hermes agent

```powershell
# Windows
./hermes/setup.ps1
# Linux / macOS / WSL2
./hermes/setup.sh
```

See [hermes/README.md](hermes/README.md) for model configuration, messaging gateways, and how the shared [skills/](skills/) directory plugs in.

## Repository layout

```text
He/
├── .claude/agents/     # 36 Claude Code subagent definitions
├── helios/             # Hermes-inspired Python agent framework + runnable agents
├── hermes/             # Integration for NousResearch/hermes-agent
├── skills/             # Shared agentskills.io-compatible skills
└── docs/               # Catalog, architecture, contribution guides
```

## Adding your own agents

Every layer is designed to grow. See [docs/ADDING_AGENTS.md](docs/ADDING_AGENTS.md) — or just ask the [agent-smith](.claude/agents/agent-smith.md) subagent to write one for you.

## License

MIT — see [LICENSE](LICENSE). The Hermes agent itself is MIT-licensed by Nous Research.
