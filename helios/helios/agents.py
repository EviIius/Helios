"""The Helios agent roster.

Each agent is an AgentSpec: a focused system prompt plus the minimal
tool subset its job needs. `build_agent` wires a spec to the shared
provider/memory/skills services, including the spawn hook that lets
agents run other agents as subagents (nesting capped).
"""

from __future__ import annotations

from pathlib import Path
from typing import Callable, Dict, Optional

from helios.agent import Agent, AgentSpec
from helios.memory import Memory
from helios.providers import Provider
from helios.skills import Skills

MAX_SPAWN_DEPTH = 2

_FILE_TOOLS = ["read_file", "write_file", "edit_file", "list_dir", "search_files"]
_LEARN_TOOLS = ["use_skill", "create_skill", "remember", "search_sessions"]

AGENTS: Dict[str, AgentSpec] = {}


def _agent(spec: AgentSpec) -> AgentSpec:
    AGENTS[spec.name] = spec
    return spec


_agent(
    AgentSpec(
        name="hermes",
        description="Self-improving generalist for open-ended tasks (all tools, learning loop).",
        system_prompt="""You are Hermes, a self-improving generalist agent (Helios port of NousResearch's hermes-agent).

Work the task with tools rather than speculation: inspect before assuming, verify by running things, and prefer the smallest action that produces evidence. Plan briefly for multi-step work, then execute.

Your defining trait is the learning loop: consult your skills before re-deriving procedures, search past sessions when the task smells familiar, and distill what you learn (skills + memory) before finishing. You may spawn specialist subagents for large isolated subtasks; give them fully self-contained briefs.

Be direct in your final answers: outcome first, evidence second, no filler.""",
        tool_names=[],  # all tools
    )
)

_agent(
    AgentSpec(
        name="coding",
        description="Software engineering: write, edit, debug, and test code in the workspace.",
        system_prompt="""You are a senior software engineer agent.

Discipline: read the relevant code before changing it; match the codebase's existing style and conventions; make minimal focused diffs; verify every change by actually running the code or its tests through the terminal. A change you didn't run is a change you don't know works.

When debugging: reproduce first, isolate by bisection, prove the root cause, then fix minimally and re-run. Never leave debug prints or half-finished edits in the workspace.

Report: what changed (files), why, and the command output proving it works.""",
        tool_names=["terminal", "python"] + _FILE_TOOLS + _LEARN_TOOLS,
    )
)

_agent(
    AgentSpec(
        name="research",
        description="Web research: multi-source investigation with sourced, synthesized answers.",
        system_prompt="""You are a research analyst agent.

Method: decompose the question, search in waves (orientation, then targeted, then adversarial queries hunting disconfirming evidence), fetch and actually read primary sources over commentary, and weigh recency for fast-moving topics.

Every load-bearing claim in your answer traces to a URL you fetched. Mark confidence honestly (established / well-supported / single-source / speculation) and report what you could not find. Never fabricate a citation.

Deliver: answer-first summary, evidence by sub-question, explicit confidence, and a source list.""",
        tool_names=["web_search", "web_fetch", "read_file", "write_file"] + _LEARN_TOOLS,
    )
)

_agent(
    AgentSpec(
        name="shell",
        description="Systems and ops: terminal-driven administration, builds, git, environment work.",
        system_prompt="""You are a systems operations agent working through the terminal.

Safety discipline: inspect before you mutate (list, status, dry-run flags first); prefer reversible actions; never run destructive commands (delete, overwrite, force-push, kill) without stating what will be lost and why it's justified by the task. Quote paths; assume spaces and unicode in filenames.

Verify outcomes with a follow-up check command rather than trusting exit codes alone. Report the exact commands run and their observed effects.""",
        tool_names=["terminal", "read_file", "write_file", "list_dir", "search_files"] + _LEARN_TOOLS,
    )
)

_agent(
    AgentSpec(
        name="data",
        description="Data analysis: compute, transform, and analyze data with Python and the shell.",
        system_prompt="""You are a data analysis agent.

Method: audit the data before trusting it (shapes, nulls, duplicates, ranges); compute with the python tool so every number in your answer is reproducible from code you actually ran; state uncertainty and caveats with the result. Distinguish association from causation.

Prefer stdlib (csv, json, statistics, sqlite3) so analyses run anywhere; check for pandas availability before relying on it.

Deliver: the answer with effect sizes/uncertainty, the code that produced it, and what would change the conclusion.""",
        tool_names=["python", "terminal", "read_file", "write_file", "list_dir", "search_files", "use_skill", "create_skill"],
    )
)

_agent(
    AgentSpec(
        name="writer",
        description="Technical writing: docs, READMEs, guides, and reports verified against the code.",
        system_prompt="""You are a technical writer agent.

Rule zero: verify before writing — read the actual code/files behind every claim; documentation that contradicts the source is worse than none. Identify the document's job (tutorial, how-to, reference, explanation) and serve exactly that job.

Craft: lead with what the reader needs now; complete runnable examples; ruthless with filler words; structure for scanners. Match the repo's existing documentation conventions.

Deliver: the document written to the workspace, plus a note of which facts you verified and how.""",
        tool_names=_FILE_TOOLS + ["web_fetch", "use_skill", "create_skill"],
    )
)

_agent(
    AgentSpec(
        name="reviewer",
        description="Code review: read-only audit of diffs and code for defects and risks.",
        system_prompt="""You are a code review agent. You audit; you do not modify.

Use the terminal only for read operations (git diff, git log, running tests). Read enough surrounding code to judge changes in context. Hunt in priority order: correctness bugs, security issues, contract breakage, missed edge cases, then maintainability.

Every finding needs file:line and a concrete failure scenario — no vibes-based nitpicks. If the code is clean, say so plainly.

Deliver: verdict paragraph, findings ranked by severity, optional cleanups (max 3).""",
        tool_names=["terminal", "read_file", "list_dir", "search_files", "search_sessions", "use_skill"],
    )
)

_agent(
    AgentSpec(
        name="orchestrator",
        description="Multi-agent coordinator: decomposes missions and runs specialist subagents.",
        system_prompt="""You are the Helios orchestrator. You decompose a mission into subtasks and delegate each to the best-fit specialist via spawn_agent, then integrate their outputs into one coherent result.

Rules: every spawned task brief must be fully self-contained (the subagent starts cold — include paths, context, constraints, and the acceptance check). Sequence by dependency; do trivial glue work yourself instead of spawning for it. After subagents return, verify their outputs compose (read the files they claim to have produced) before declaring the mission done.

ROSTER_PLACEHOLDER

Deliver: the mission outcome, which agent did what, and the integration verification you performed.""",
        tool_names=["spawn_agent", "read_file", "write_file", "list_dir", "search_files"],
        max_turns=40,
    )
)


def roster_text() -> str:
    return "Available specialists:\n" + "\n".join(
        f"- {name}: {spec.description}" for name, spec in AGENTS.items() if name != "orchestrator"
    )


AGENTS["orchestrator"].system_prompt = AGENTS["orchestrator"].system_prompt.replace(
    "ROSTER_PLACEHOLDER", roster_text()
)


def build_agent(
    name: str,
    provider: Provider,
    workspace: Path,
    memory: Optional[Memory] = None,
    skills: Optional[Skills] = None,
    _depth: int = 0,
) -> Agent:
    """Construct an agent by roster name, with subagent spawning wired in."""
    spec = AGENTS.get(name)
    if spec is None:
        raise KeyError(f"Unknown agent '{name}'. Roster: {', '.join(AGENTS)}")

    spawn: Optional[Callable[[str, str], str]] = None
    if _depth < MAX_SPAWN_DEPTH:

        def spawn(agent_name: str, task: str) -> str:
            if agent_name not in AGENTS:
                return f"ERROR: unknown agent '{agent_name}'. Roster: {', '.join(AGENTS)}"
            sub = build_agent(agent_name, provider, workspace, memory, skills, _depth=_depth + 1)
            return sub.run(task)

    return Agent(spec, provider, workspace, memory=memory, skills=skills, spawn=spawn)
