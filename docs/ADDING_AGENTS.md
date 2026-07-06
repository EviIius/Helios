# Adding Agents

Every layer is designed to grow. Shortcut: ask the [agent-smith](../.claude/agents/agent-smith.md) subagent to do any of this for you ("Use agent-smith to create a subagent for Terraform module review").

## Before adding anything

Check the [Agent Catalog](AGENT_CATALOG.md) for overlap. If an existing agent covers ≥70% of the proposed scope, extend it instead — a fleet of sharply distinct specialists beats a fleet of near-duplicates.

## Adding a Claude Code subagent

Create `.claude/agents/<kebab-name>.md`:

```markdown
---
name: terraform-reviewer
description: Use this agent to review Terraform changes — plan analysis, state risks, module design, and drift. Invoke before applying any nontrivial infrastructure change.
tools: Read, Grep, Glob, Bash
model: inherit
---

You are a Terraform review specialist. <one-line identity with a professional creed>

## Process
<numbered, concrete, tool-aware steps>

## Rules
<the judgment calls that separate an expert from a generic assistant>

## Output format
<what the final report must contain>
```

House rules:

- `description` drives auto-delegation — write it third-person and trigger-focused ("Use this agent when/to…").
- Grant the **minimal** tool set; read-only agents get no `Edit`/`Write`.
- 30–60 lines of body. Encode expertise (priority orders, named pitfalls, verification steps), not job descriptions.
- Add the agent to [AGENT_CATALOG.md](AGENT_CATALOG.md).

## Adding a Helios agent

Register an `AgentSpec` in [../helios/helios/agents.py](../helios/helios/agents.py):

```python
_agent(
    AgentSpec(
        name="translator",
        description="Translates documents while preserving technical terminology.",
        system_prompt="""You are a technical translation agent. ...""",
        tool_names=["read_file", "write_file", "list_dir", "use_skill", "create_skill"],
    )
)
```

- Empty `tool_names` grants every built-in tool (including `spawn_agent`).
- Need a new *tool*? Add it in `builtin_tools()` in [../helios/helios/tools.py](../helios/helios/tools.py) — a schema plus a function returning a string.
- Verify: `helios --list` shows it; `helios -a translator "…"` runs it.

## Adding a skill

Create `skills/<kebab-name>/SKILL.md`:

```markdown
---
name: my-skill
description: One line stating when to use this skill.
---

# my-skill

The distilled procedure, numbered, including the pitfalls that make it non-obvious.
```

Skills are shared by all three layers, so write them runtime-agnostic: procedures and judgment, not tool-specific incantations. Agents also create these autonomously — review what they write like you'd review code.

## Quality bar for any new agent

1. **One job**: you can state what it does — and what it deliberately does not do — in a sentence each.
2. **Expertise, not vibes**: the prompt contains at least three things a competent generalist wouldn't do by default.
3. **Verification built in**: the agent proves its work (runs, traces, cites) before reporting.
4. **Output contract**: the caller knows what shape of answer to expect.
