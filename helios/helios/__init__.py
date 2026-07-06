"""Helios — a Hermes-inspired lightweight agent framework.

Core ideas ported from NousResearch/hermes-agent:
  * a simple, transparent tool-calling loop (`helios.agent.Agent`)
  * persistent curated memory in MEMORY.md plus full-text search over
    past sessions (`helios.memory.Memory`)
  * a learning loop: agents consult, create, and improve reusable
    skills stored as agentskills.io-style SKILL.md files
    (`helios.skills.Skills`)
  * no model lock-in: OpenAI-compatible endpoints (Nous Portal,
    OpenRouter, OpenAI, local) and the Anthropic API
    (`helios.providers`)
"""

from helios.agent import Agent, AgentSpec
from helios.memory import Memory
from helios.providers import get_provider
from helios.skills import Skills

__version__ = "0.1.0"

__all__ = ["Agent", "AgentSpec", "Memory", "Skills", "get_provider", "__version__"]
