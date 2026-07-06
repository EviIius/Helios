"""Helios CLI.

    helios --list                          # show the roster
    helios "fix the failing test"          # one-shot with the hermes generalist
    helios -a coding "add retry to db.py"  # one-shot with a specialist
    helios -a research                     # interactive REPL with a specialist
    helios                                 # interactive REPL with hermes
"""

from __future__ import annotations

import argparse
import os
import sys
from pathlib import Path

from helios.agents import AGENTS, build_agent
from helios.memory import Memory
from helios.providers import ProviderError, get_provider
from helios.skills import Skills

_DIM = "\033[2m"
_CYAN = "\033[36m"
_YELLOW = "\033[33m"
_RESET = "\033[0m"


def _default_home() -> Path:
    env = os.environ.get("HELIOS_HOME")
    if env:
        return Path(env)
    return Path(__file__).resolve().parents[1] / "workspace"


def _default_skills() -> Path:
    env = os.environ.get("HELIOS_SKILLS")
    if env:
        return Path(env)
    repo_skills = Path(__file__).resolve().parents[2] / "skills"
    return repo_skills


def _print_event(kind: str, text: str) -> None:
    if kind == "text":
        print(text)
    elif kind == "tool":
        print(f"{_CYAN}→ {text}{_RESET}")
    elif kind == "result":
        preview = text if len(text) <= 400 else text[:400] + " …"
        print(f"{_DIM}{preview}{_RESET}")
    elif kind == "error":
        print(f"{_YELLOW}! {text}{_RESET}", file=sys.stderr)


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(prog="helios", description="Hermes-inspired agent runner.")
    parser.add_argument("task", nargs="*", help="Task for the agent (omit for interactive REPL)")
    parser.add_argument("-a", "--agent", default="hermes", help="Agent name (default: hermes)")
    parser.add_argument("--list", action="store_true", help="List available agents and exit")
    parser.add_argument("--provider", help="Force provider: custom | nous | openrouter | openai | anthropic")
    parser.add_argument("--model", help="Override the provider's default model")
    parser.add_argument("--workspace", default=".", help="Working directory for the agent (default: cwd)")
    parser.add_argument("--home", help="State directory for memory/sessions (default: $HELIOS_HOME or helios/workspace)")
    parser.add_argument("--no-memory", action="store_true", help="Run without persistent memory/session logging")
    args = parser.parse_args(argv)

    if args.list:
        width = max(len(n) for n in AGENTS)
        for name, spec in AGENTS.items():
            print(f"{name:<{width}}  {spec.description}")
        return 0

    if args.agent not in AGENTS:
        print(f"Unknown agent '{args.agent}'. Roster: {', '.join(AGENTS)}", file=sys.stderr)
        return 2

    try:
        provider = get_provider(args.provider, args.model)
    except ProviderError as exc:
        print(f"Provider error: {exc}", file=sys.stderr)
        return 2

    memory = None if args.no_memory else Memory(Path(args.home) if args.home else _default_home())
    skills = Skills(_default_skills())
    agent = build_agent(args.agent, provider, Path(args.workspace).resolve(), memory=memory, skills=skills)

    print(f"{_DIM}helios · agent={args.agent} · model={provider.name}:{provider.model}{_RESET}")

    try:
        if args.task:
            answer = agent.run(" ".join(args.task), on_event=_print_event)
            if not answer.endswith("\n"):
                print()
            return 0
        # REPL — conversation persists across turns on the same Agent.
        print(f"{_DIM}Interactive mode. 'exit' to quit.{_RESET}")
        while True:
            try:
                line = input(f"{_CYAN}you>{_RESET} ").strip()
            except (EOFError, KeyboardInterrupt):
                print()
                break
            if line.lower() in {"exit", "quit", "q"}:
                break
            if not line:
                continue
            agent.run(line, on_event=_print_event)
        return 0
    finally:
        if memory is not None:
            memory.close()


if __name__ == "__main__":
    sys.exit(main())
