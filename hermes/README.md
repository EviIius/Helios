# Hermes Integration

This directory integrates [NousResearch/hermes-agent](https://github.com/NousResearch/hermes-agent) — the self-improving agent this whole repository is inspired by — so it runs side-by-side with the Claude Code fleet and Helios.

## What Hermes is

Hermes is Nous Research's MIT-licensed agent with a built-in learning loop: it creates skills from experience, improves them during use, nudges itself to persist knowledge, searches its own past conversations (SQLite FTS5), and builds a model of you across sessions. It runs as a terminal UI or through Telegram/Discord/Slack/WhatsApp/Signal/Email gateways, executes on six terminal backends (local, Docker, SSH, Singularity, Modal, Daytona), and works with any model provider — Nous Portal, OpenRouter, OpenAI, or your own endpoint.

## Install

**Windows (PowerShell)** — official installer (bundles uv, Python 3.11, Node.js, ripgrep, ffmpeg, MinGit; no admin required):

```powershell
./setup.ps1            # runs the official installer
./setup.ps1 -Source    # additionally shallow-clones the source to ../vendor/hermes-agent
```

**Linux / macOS / WSL2 / Termux:**

```bash
./setup.sh             # runs the official installer
./setup.sh --source    # additionally shallow-clones the source to ../vendor/hermes-agent
```

(The source tree is ~hundreds of MB with history, which is why it's cloned shallow into the gitignored `vendor/` directory rather than vendored as a submodule.)

## Configure

```powershell
hermes setup          # full configuration wizard
hermes model          # pick provider/model (Nous Portal, OpenRouter, OpenAI, custom)
hermes tools          # configure the 40+ tool settings
```

Copy [config/env.example](config/env.example) to `.env` in your Hermes config location for a keys template. Inside a conversation, switch models any time with `/model provider:model`.

## How this repo plugs in

**Shared skills — one learning loop, three consumers.** Hermes speaks the [agentskills.io](https://agentskills.io) `SKILL.md` standard, and so does everything in this repository. The repo-level [../skills/](../skills/) directory is the shared library:

- Hermes: point its skills directory at this repo's `skills/` (see `hermes setup` / skills configuration), or copy/symlink entries in. Skills Hermes creates autonomously can be committed back here.
- Helios agents load the same directory automatically and add to it via their `create_skill` tool.
- Claude Code's `hermes` subagent ([../.claude/agents/hermes.md](../.claude/agents/hermes.md)) reads and writes the same directory.

**Shared memory notes.** The Claude Code `hermes` subagent persists durable facts to [memory/MEMORY.md](memory/MEMORY.md) in this directory — the same curated-memory convention Hermes itself uses (`MEMORY.md` + `USER.md`). If you run the real Hermes on this machine, you can seed its memory from this file.

**Division of labor** (a working default):

| Task | Best runner |
| --- | --- |
| Work inside this repo, code changes, reviews | Claude Code fleet ([../.claude/agents/](../.claude/agents/)) |
| Scriptable/embeddable agents, custom pipelines, offline models | Helios ([../helios/](../helios/)) |
| Always-on assistant: messaging gateways, cron jobs, cloud/VPS persistence | Hermes |

## Useful commands

```text
hermes                 # interactive terminal UI
hermes gateway         # start the messaging gateway (Telegram/Discord/...)
/skills                # browse skills in-conversation
/model                 # switch model in-conversation
```

Docs: <https://github.com/NousResearch/hermes-agent> — see its `docs/` for environment-variable reference and gateway setup.
