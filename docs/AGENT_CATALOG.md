# Agent Catalog

Every agent in this repository, by layer. See [ARCHITECTURE.md](ARCHITECTURE.md) for how the layers relate and [ADDING_AGENTS.md](ADDING_AGENTS.md) for growing the fleet.

## Claude Code subagents — [.claude/agents/](../.claude/agents/)

Available automatically inside Claude Code in this repo (36 agents). Invoke explicitly ("Use the debugger agent to…") or let Claude auto-delegate.

### Engineering

| Agent | Use for |
| --- | --- |
| [code-reviewer](../.claude/agents/code-reviewer.md) | Reviewing diffs/PRs for bugs, security, and maintainability |
| [debugger](../.claude/agents/debugger.md) | Root-causing failures: reproduce → isolate → prove → fix |
| [test-engineer](../.claude/agents/test-engineer.md) | Writing/repairing tests, coverage strategy, de-flaking |
| [refactoring-specialist](../.claude/agents/refactoring-specialist.md) | Behavior-preserving restructuring with a safety net |
| [performance-optimizer](../.claude/agents/performance-optimizer.md) | Profiling, hotspots, algorithmic fixes — measure, don't guess |
| [api-designer](../.claude/agents/api-designer.md) | REST/GraphQL/gRPC contracts, versioning, OpenAPI specs |
| [database-architect](../.claude/agents/database-architect.md) | Schema design, safe migrations, indexing, query tuning |
| [frontend-engineer](../.claude/agents/frontend-engineer.md) | Web UI: components, state, styling, forms, a11y basics |
| [backend-engineer](../.claude/agents/backend-engineer.md) | Services, endpoints, jobs, queues, caching, auth flows |
| [mobile-engineer](../.claude/agents/mobile-engineer.md) | iOS/Android/React Native/Flutter with lifecycle discipline |
| [legacy-modernizer](../.claude/agents/legacy-modernizer.md) | Upgrades and incremental rewrites (strangler fig) |
| [code-golfer](../.claude/agents/code-golfer.md) | Shrinking code: dead code, needless abstraction, duplication |

### Security & reliability

| Agent | Use for |
| --- | --- |
| [security-auditor](../.claude/agents/security-auditor.md) | Defensive vulnerability review, OWASP, threat modeling |
| [dependency-auditor](../.claude/agents/dependency-auditor.md) | CVEs, supply-chain health, licenses, upgrade plans |
| [incident-responder](../.claude/agents/incident-responder.md) | Outage triage, mitigation, blameless postmortems |
| [devops-engineer](../.claude/agents/devops-engineer.md) | CI/CD, Docker, IaC, Kubernetes, deploy automation |
| [sre-observability](../.claude/agents/sre-observability.md) | SLOs, metrics/logs/traces, alerts that page on symptoms |
| [release-manager](../.claude/agents/release-manager.md) | Version decisions, changelogs, release notes, tagging |

### Data & AI

| Agent | Use for |
| --- | --- |
| [data-engineer](../.claude/agents/data-engineer.md) | Idempotent pipelines, warehouse modeling, quality checks |
| [data-scientist](../.claude/agents/data-scientist.md) | Analysis with stated uncertainty, stats, visualization |
| [ml-engineer](../.claude/agents/ml-engineer.md) | Training, leakage-proof evaluation, serving |
| [prompt-engineer](../.claude/agents/prompt-engineer.md) | Prompt/agent design, evals, LLM failure debugging |

### Research & knowledge

| Agent | Use for |
| --- | --- |
| [deep-researcher](../.claude/agents/deep-researcher.md) | Multi-source web research with citations and confidence |
| [codebase-cartographer](../.claude/agents/codebase-cartographer.md) | Mapping unfamiliar codebases, impact analysis |
| [technical-writer](../.claude/agents/technical-writer.md) | Docs verified against the code, READMEs, tutorials |
| [git-historian](../.claude/agents/git-historian.md) | Repo archaeology: bisect, blame, churn, decision history |
| [code-tutor](../.claude/agents/code-tutor.md) | Learning-oriented explanation of code and concepts |

### Product & planning

| Agent | Use for |
| --- | --- |
| [architect-planner](../.claude/agents/architect-planner.md) | Implementation plans, option analysis, ADRs |
| [product-strategist](../.claude/agents/product-strategist.md) | Requirements, user stories, success metrics, scoping |
| [ux-reviewer](../.claude/agents/ux-reviewer.md) | Usability audits of flows as actually implemented |
| [accessibility-auditor](../.claude/agents/accessibility-auditor.md) | WCAG 2.2 audits and fixes |
| [comms-drafter](../.claude/agents/comms-drafter.md) | PR descriptions, RFCs, status updates, incident comms |
| [automation-scripter](../.claude/agents/automation-scripter.md) | Safe scripts and task automation (PowerShell/sh/Python) |

### Meta (Hermes-inspired)

| Agent | Use for |
| --- | --- |
| [hermes](../.claude/agents/hermes.md) | Self-improving generalist: recall → work → distill; maintains [skills/](../skills/) and [hermes/memory/](../hermes/memory/) |
| [agent-smith](../.claude/agents/agent-smith.md) | Creating new agents for any layer of this repo |
| [orchestrator](../.claude/agents/orchestrator.md) | Decomposing missions into dispatch plans across the fleet |

## Helios agents — [helios/](../helios/)

Runnable from any terminal: `helios -a <name> "task"` (see [helios/README.md](../helios/README.md) for setup).

| Agent | Job |
| --- | --- |
| `hermes` | Self-improving generalist — all tools, learning loop, spawns specialists |
| `coding` | Software engineering with run-it-to-prove-it discipline |
| `research` | Sourced multi-wave web research |
| `shell` | Terminal-driven ops, safety-first |
| `data` | Reproducible data analysis via Python |
| `writer` | Technical writing verified against source |
| `reviewer` | Read-only code review |
| `orchestrator` | Spawns and integrates the specialists above |

## The real Hermes agent — [hermes/](../hermes/)

NousResearch's full agent (terminal UI + messaging gateways + 40+ tools + learning loop). Install via `hermes/setup.ps1` or `hermes/setup.sh`; integration notes in [hermes/README.md](../hermes/README.md).

## Shared skills — [skills/](../skills/)

agentskills.io-compatible procedures usable by all three layers, and growable by all three (Hermes autonomously, Helios via `create_skill`, Claude Code via the `hermes` subagent):

| Skill | Use for |
| --- | --- |
| [git-commit-pro](../skills/git-commit-pro/SKILL.md) | Atomic, convention-matching, verified commits |
| [code-review-checklist](../skills/code-review-checklist/SKILL.md) | Prioritized review hunting order with verification discipline |
| [research-brief](../skills/research-brief/SKILL.md) | Wave-based research with confidence levels |
| [incident-postmortem](../skills/incident-postmortem/SKILL.md) | Blameless postmortem structure |
| [changelog-writer](../skills/changelog-writer/SKILL.md) | Accurate changelogs + human release notes from git history |
| [repo-onboarding](../skills/repo-onboarding/SKILL.md) | The 20-minute map of an unfamiliar repo |
