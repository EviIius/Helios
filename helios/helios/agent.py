"""The Helios agent loop.

The whole trick, made legible: assemble a system prompt (spec + memory +
skill roster), then loop — model replies, tool calls execute, results
return — until the model answers in plain text or the turn budget runs
out. Every message is logged to the session store for future recall.
"""

from __future__ import annotations

import datetime as _dt
import json
import platform
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional

from helios.memory import Memory
from helios.providers import Provider, Reply
from helios.skills import Skills
from helios.tools import ALL_TOOL_NAMES, Tool, ToolContext, builtin_tools

Event = Callable[[str, str], None]  # (kind, text) -> None; kinds: text, tool, result, error


@dataclass
class AgentSpec:
    name: str
    description: str
    system_prompt: str
    tool_names: List[str] = field(default_factory=list)  # empty = all built-ins
    max_turns: int = 30


LEARNING_NUDGE = """
## Learning loop (do not skip)

Before finishing a task that involved a non-obvious multi-step procedure:
- If a skill guided you and was wrong or incomplete, improve it with create_skill (same name overwrites).
- If no skill covered it and it will recur, distill it into a new skill with create_skill.
- Persist durable non-obvious facts (user preferences, environment quirks, decisions) with remember.
Skip only when nothing reusable was learned — and be suspicious of that conclusion.
"""


class Agent:
    def __init__(
        self,
        spec: AgentSpec,
        provider: Provider,
        workspace: Path,
        memory: Optional[Memory] = None,
        skills: Optional[Skills] = None,
        spawn: Optional[Callable[[str, str], str]] = None,
    ):
        self.spec = spec
        self.provider = provider
        self.workspace = Path(workspace)
        self.memory = memory
        self.skills = skills
        ctx = ToolContext(workspace=self.workspace, memory=memory, skills=skills, spawn=spawn)
        all_tools = builtin_tools(ctx)
        if spec.tool_names:
            unknown = [n for n in spec.tool_names if n not in ALL_TOOL_NAMES]
            if unknown:
                raise ValueError(f"Agent '{spec.name}' requests unknown tools: {unknown}")
            # Known tools whose backing service is absent (no memory/skills/spawn
            # in this context) are dropped rather than fatal.
            self.tools: Dict[str, Tool] = {n: all_tools[n] for n in spec.tool_names if n in all_tools}
        else:
            self.tools = all_tools
        self.session_id = memory.new_session() if memory else "ephemeral"
        self.messages: List[Dict[str, Any]] = [{"role": "system", "content": self._system_prompt()}]

    def _system_prompt(self) -> str:
        parts = [self.spec.system_prompt.strip()]
        parts.append(
            "## Environment\n"
            f"- Workspace: {self.workspace}\n"
            f"- Platform: {platform.system()} {platform.release()}\n"
            f"- Date: {_dt.date.today().isoformat()}\n"
            f"- Model: {self.provider.name}:{self.provider.model}"
        )
        if self.memory is not None:
            mem = self.memory.read_memory().strip()
            if mem:
                parts.append("## Persistent memory (curated across sessions)\n" + mem)
        if self.skills is not None:
            parts.append(
                "## Available skills (load with use_skill before re-deriving a known procedure)\n"
                + self.skills.summary()
            )
        if self.skills is not None and {"create_skill", "remember"} & set(self.tools):
            parts.append(LEARNING_NUDGE.strip())
        return "\n\n".join(parts)

    # ---------------------------------------------------------------- run
    def run(self, task: str, on_event: Optional[Event] = None) -> str:
        """Run one task to completion. The conversation persists on the
        instance, so successive calls continue the same session (REPL)."""
        emit = on_event or (lambda kind, text: None)
        self._log("user", task)
        self.messages.append({"role": "user", "content": task})
        tool_schemas = [t.to_openai() for t in self.tools.values()]

        for _ in range(self.spec.max_turns):
            reply: Reply = self.provider.chat(self.messages, tools=tool_schemas)
            self.messages.append(reply.to_assistant_message())
            if reply.content:
                self._log("assistant", reply.content)
                emit("text", reply.content)

            if not reply.tool_calls:
                return reply.content or "(agent returned no content)"

            for call in reply.tool_calls:
                emit("tool", f"{call.name}({json.dumps(call.arguments)[:200]})")
                tool = self.tools.get(call.name)
                if tool is None:
                    result = f"ERROR: unknown tool '{call.name}'. Available: {', '.join(self.tools)}"
                else:
                    result = tool.run(call.arguments)
                self._log("tool", f"{call.name} -> {result}")
                emit("result", result)
                self.messages.append({"role": "tool", "tool_call_id": call.id, "content": result})

        final = "Turn budget exhausted before the task completed. Progress so far is logged in the session."
        emit("error", final)
        return final

    def _log(self, role: str, content: str) -> None:
        if self.memory is not None:
            self.memory.log(self.session_id, self.spec.name, role, content)
