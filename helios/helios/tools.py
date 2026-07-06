"""Helios tool system.

Tools are plain functions wrapped with a JSON schema. `builtin_tools`
builds the standard set against a `ToolContext` (workspace, memory,
skills) so agents get terminal, file, search, web, memory, and skill
tools out of the box — mirroring the hermes-agent toolset in miniature.
"""

from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import sys
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional

import httpx

MAX_OUTPUT = 8000  # chars returned to the model per tool call

# Every tool builtin_tools can produce. Some register only when their backing
# service is present (memory, skills, spawn); specs may request them anyway
# and they are dropped when unavailable rather than erroring.
ALL_TOOL_NAMES = [
    "terminal",
    "python",
    "read_file",
    "write_file",
    "edit_file",
    "list_dir",
    "search_files",
    "web_fetch",
    "web_search",
    "remember",
    "search_sessions",
    "use_skill",
    "create_skill",
    "spawn_agent",
]


def truncate(text: str, limit: int = MAX_OUTPUT) -> str:
    if len(text) <= limit:
        return text
    return text[:limit] + f"\n... [truncated {len(text) - limit} chars]"


@dataclass
class Tool:
    name: str
    description: str
    parameters: Dict[str, Any]
    func: Callable[..., str]

    def to_openai(self) -> Dict[str, Any]:
        return {
            "type": "function",
            "function": {
                "name": self.name,
                "description": self.description,
                "parameters": self.parameters,
            },
        }

    def run(self, arguments: Dict[str, Any]) -> str:
        try:
            result = self.func(**arguments)
            return truncate(str(result))
        except TypeError as exc:
            return f"ERROR: bad arguments for {self.name}: {exc}"
        except Exception as exc:  # tool failures go back to the model, not up the stack
            return f"ERROR: {type(exc).__name__}: {exc}"


def _schema(properties: Dict[str, Dict[str, Any]], required: List[str]) -> Dict[str, Any]:
    return {"type": "object", "properties": properties, "required": required}


@dataclass
class ToolContext:
    """Shared services handed to built-in tools."""

    workspace: Path
    memory: Any = None  # helios.memory.Memory
    skills: Any = None  # helios.skills.Skills
    spawn: Optional[Callable[[str, str], str]] = None  # orchestrator hook
    extra: Dict[str, Any] = field(default_factory=dict)


def builtin_tools(ctx: ToolContext) -> Dict[str, Tool]:
    """Build the standard toolset. Agents pick subsets by name."""

    tools: Dict[str, Tool] = {}

    def register(name: str, description: str, properties: Dict, required: List[str]):
        def deco(fn):
            tools[name] = Tool(name, description, _schema(properties, required), fn)
            return fn

        return deco

    # ------------------------------------------------------------- terminal
    @register(
        "terminal",
        "Run a shell command and return stdout+stderr with the exit code. "
        "Use for builds, tests, git, package managers, and system inspection.",
        {
            "command": {"type": "string", "description": "The command to run"},
            "timeout": {"type": "integer", "description": "Seconds before the command is killed (default 120)"},
        },
        ["command"],
    )
    def terminal(command: str, timeout: int = 120) -> str:
        try:
            proc = subprocess.run(
                command,
                shell=True,
                capture_output=True,
                text=True,
                timeout=timeout,
                cwd=str(ctx.workspace),
                errors="replace",
            )
        except subprocess.TimeoutExpired:
            return f"ERROR: command timed out after {timeout}s"
        out = (proc.stdout or "") + (("\n[stderr]\n" + proc.stderr) if proc.stderr else "")
        return f"[exit {proc.returncode}]\n{out.strip() or '(no output)'}"

    # ------------------------------------------------------------- python
    @register(
        "python",
        "Execute a Python snippet in a fresh interpreter and return its output. "
        "Good for calculations, data munging, and quick checks.",
        {"code": {"type": "string", "description": "Python source to execute"}},
        ["code"],
    )
    def python(code: str) -> str:
        try:
            proc = subprocess.run(
                [sys.executable, "-c", code],
                capture_output=True,
                text=True,
                timeout=120,
                cwd=str(ctx.workspace),
                errors="replace",
            )
        except subprocess.TimeoutExpired:
            return "ERROR: python snippet timed out after 120s"
        out = (proc.stdout or "") + (("\n[stderr]\n" + proc.stderr) if proc.stderr else "")
        return f"[exit {proc.returncode}]\n{out.strip() or '(no output)'}"

    # ------------------------------------------------------------- files
    @register(
        "read_file",
        "Read a text file (optionally a line range). Paths resolve against the workspace.",
        {
            "path": {"type": "string"},
            "start_line": {"type": "integer", "description": "1-based first line (default 1)"},
            "max_lines": {"type": "integer", "description": "Max lines to return (default 400)"},
        },
        ["path"],
    )
    def read_file(path: str, start_line: int = 1, max_lines: int = 400) -> str:
        p = _resolve(ctx.workspace, path)
        lines = p.read_text(encoding="utf-8", errors="replace").splitlines()
        chunk = lines[start_line - 1 : start_line - 1 + max_lines]
        numbered = [f"{i}\t{line}" for i, line in enumerate(chunk, start=start_line)]
        header = f"[{p} — {len(lines)} lines total, showing {start_line}..{start_line + len(chunk) - 1}]"
        return header + "\n" + "\n".join(numbered)

    @register(
        "write_file",
        "Create or overwrite a text file with the given content. Creates parent directories.",
        {"path": {"type": "string"}, "content": {"type": "string"}},
        ["path", "content"],
    )
    def write_file(path: str, content: str) -> str:
        p = _resolve(ctx.workspace, path)
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(content, encoding="utf-8")
        return f"Wrote {len(content)} chars to {p}"

    @register(
        "edit_file",
        "Replace an exact string in a file once. The old string must appear exactly once.",
        {
            "path": {"type": "string"},
            "old": {"type": "string", "description": "Exact text to replace (must be unique in the file)"},
            "new": {"type": "string"},
        },
        ["path", "old", "new"],
    )
    def edit_file(path: str, old: str, new: str) -> str:
        p = _resolve(ctx.workspace, path)
        text = p.read_text(encoding="utf-8", errors="replace")
        count = text.count(old)
        if count == 0:
            return "ERROR: old string not found in file"
        if count > 1:
            return f"ERROR: old string appears {count} times; provide more context to make it unique"
        p.write_text(text.replace(old, new, 1), encoding="utf-8")
        return f"Edited {p}"

    @register(
        "list_dir",
        "List a directory's entries (name, type, size).",
        {"path": {"type": "string", "description": "Directory path (default: workspace root)"}},
        [],
    )
    def list_dir(path: str = ".") -> str:
        p = _resolve(ctx.workspace, path)
        rows = []
        for entry in sorted(p.iterdir(), key=lambda e: (e.is_file(), e.name.lower())):
            kind = "dir " if entry.is_dir() else "file"
            size = entry.stat().st_size if entry.is_file() else ""
            rows.append(f"{kind}  {entry.name}  {size}")
        return f"[{p}]\n" + ("\n".join(rows) or "(empty)")

    @register(
        "search_files",
        "Search file contents for a regex (ripgrep if available, pure-Python fallback). "
        "Returns matching lines as path:line:text.",
        {
            "pattern": {"type": "string", "description": "Regular expression to search for"},
            "path": {"type": "string", "description": "Directory to search (default: workspace root)"},
            "glob": {"type": "string", "description": "Filename glob filter, e.g. *.py"},
        },
        ["pattern"],
    )
    def search_files(pattern: str, path: str = ".", glob: str = "") -> str:
        root = _resolve(ctx.workspace, path)
        if shutil.which("rg"):
            cmd = ["rg", "-n", "--no-heading", "--max-count", "200", pattern, str(root)]
            if glob:
                cmd[1:1] = ["--glob", glob]
            proc = subprocess.run(cmd, capture_output=True, text=True, timeout=60, errors="replace")
            return proc.stdout.strip() or "(no matches)"
        rx = re.compile(pattern)
        hits: List[str] = []
        for f in root.rglob(glob or "*"):
            if not f.is_file() or f.stat().st_size > 2_000_000:
                continue
            try:
                for i, line in enumerate(f.read_text(encoding="utf-8", errors="replace").splitlines(), 1):
                    if rx.search(line):
                        hits.append(f"{f}:{i}:{line.strip()}")
                        if len(hits) >= 200:
                            return "\n".join(hits)
            except OSError:
                continue
        return "\n".join(hits) or "(no matches)"

    # ------------------------------------------------------------- web
    @register(
        "web_fetch",
        "Fetch a URL and return its text content (HTML crudely stripped to text).",
        {"url": {"type": "string"}},
        ["url"],
    )
    def web_fetch(url: str) -> str:
        resp = httpx.get(url, follow_redirects=True, timeout=60, headers={"User-Agent": "helios-agent/0.1"})
        content_type = resp.headers.get("content-type", "")
        body = resp.text
        if "html" in content_type:
            body = re.sub(r"(?is)<(script|style|noscript).*?</\1>", " ", body)
            body = re.sub(r"(?s)<[^>]+>", " ", body)
            body = re.sub(r"\s+", " ", body)
        return f"[HTTP {resp.status_code} {content_type}]\n{body.strip()}"

    @register(
        "web_search",
        "Search the web (DuckDuckGo HTML endpoint; best-effort) and return result titles and URLs.",
        {"query": {"type": "string"}},
        ["query"],
    )
    def web_search(query: str) -> str:
        resp = httpx.get(
            "https://html.duckduckgo.com/html/",
            params={"q": query},
            timeout=60,
            headers={"User-Agent": "Mozilla/5.0 (helios-agent)"},
            follow_redirects=True,
        )
        links = re.findall(r'<a[^>]+class="result__a"[^>]+href="([^"]+)"[^>]*>(.*?)</a>', resp.text)
        if not links:
            return "(no results — the endpoint may be rate-limiting; try web_fetch on a known URL instead)"
        out = []
        for href, title in links[:10]:
            title = re.sub(r"<[^>]+>", "", title)
            out.append(f"- {title}\n  {href}")
        return "\n".join(out)

    # ------------------------------------------------------------- memory
    if ctx.memory is not None:

        @register(
            "remember",
            "Persist a durable fact to MEMORY.md (user preferences, environment quirks, decisions). "
            "Use for things worth knowing in future sessions, not session-local details.",
            {"fact": {"type": "string", "description": "One-line fact to remember"}},
            ["fact"],
        )
        def remember(fact: str) -> str:
            ctx.memory.remember(fact)
            return "Saved to MEMORY.md"

        @register(
            "search_sessions",
            "Full-text search across past session transcripts (SQLite FTS5). "
            "Use to recall what was done or decided in earlier conversations.",
            {"query": {"type": "string"}, "limit": {"type": "integer", "description": "Max hits (default 8)"}},
            ["query"],
        )
        def search_sessions(query: str, limit: int = 8) -> str:
            hits = ctx.memory.search(query, limit=limit)
            if not hits:
                return "(no matching past-session content)"
            return "\n\n".join(f"[{h['ts']} | {h['agent']} | {h['role']}]\n{h['snippet']}" for h in hits)

    # ------------------------------------------------------------- skills
    if ctx.skills is not None:

        @register(
            "use_skill",
            "Load the full body of a skill by name. Skills are distilled procedures from past "
            "experience — consult one before re-deriving a known workflow.",
            {"name": {"type": "string"}},
            ["name"],
        )
        def use_skill(name: str) -> str:
            body = ctx.skills.get(name)
            return body if body is not None else f"ERROR: no skill named '{name}'. Known: {', '.join(ctx.skills.names())}"

        @register(
            "create_skill",
            "Create or update a reusable skill (agentskills.io SKILL.md format). Use after completing "
            "a non-obvious multi-step procedure likely to recur — this is your learning loop.",
            {
                "name": {"type": "string", "description": "kebab-case skill name"},
                "description": {"type": "string", "description": "One line: when to use this skill"},
                "body": {"type": "string", "description": "The procedure in markdown, including pitfalls"},
            },
            ["name", "description", "body"],
        )
        def create_skill(name: str, description: str, body: str) -> str:
            path = ctx.skills.create(name, description, body)
            return f"Skill saved to {path}"

    # ------------------------------------------------------------- subagents
    if ctx.spawn is not None:

        @register(
            "spawn_agent",
            "Run another Helios agent on a self-contained task and return its final answer. "
            "The subagent starts cold: include all context it needs in the task text.",
            {
                "agent": {"type": "string", "description": "Agent name (see roster in your system prompt)"},
                "task": {"type": "string", "description": "Complete, self-contained task brief"},
            },
            ["agent", "task"],
        )
        def spawn_agent(agent: str, task: str) -> str:
            return ctx.spawn(agent, task)

    return tools


def _resolve(workspace: Path, path: str) -> Path:
    p = Path(path)
    if not p.is_absolute():
        p = workspace / p
    return p
