"""Skill store: agentskills.io-compatible SKILL.md files.

The same skills/ directory is shared by Helios agents, the real Hermes
agent, and Claude Code — one learning loop, three consumers. Each skill
is a directory containing SKILL.md with `name`/`description` frontmatter
and a markdown body holding the distilled procedure.
"""

from __future__ import annotations

import re
from pathlib import Path
from typing import Dict, List, Optional


class Skills:
    def __init__(self, root: Path):
        self.root = Path(root)

    # ------------------------------------------------------------ reading
    def list(self) -> List[Dict[str, str]]:
        """Return [{name, description}] for every skill found."""
        out: List[Dict[str, str]] = []
        if not self.root.is_dir():
            return out
        for skill_md in sorted(self.root.glob("*/SKILL.md")):
            meta = _parse_frontmatter(skill_md.read_text(encoding="utf-8", errors="replace"))
            name = meta.get("name", skill_md.parent.name)
            out.append({"name": name, "description": meta.get("description", "")})
        return out

    def names(self) -> List[str]:
        return [s["name"] for s in self.list()]

    def get(self, name: str) -> Optional[str]:
        """Return the full SKILL.md body (without frontmatter) for a skill."""
        path = self._path_for(name)
        if path is None:
            return None
        text = path.read_text(encoding="utf-8", errors="replace")
        return _strip_frontmatter(text)

    # ------------------------------------------------------------ writing
    def create(self, name: str, description: str, body: str) -> Path:
        """Create or update a skill. Returns the SKILL.md path."""
        slug = re.sub(r"[^a-z0-9-]+", "-", name.strip().lower()).strip("-") or "unnamed-skill"
        skill_dir = self.root / slug
        skill_dir.mkdir(parents=True, exist_ok=True)
        path = skill_dir / "SKILL.md"
        description = description.strip().replace("\n", " ")
        content = f"---\nname: {slug}\ndescription: {description}\n---\n\n{body.strip()}\n"
        path.write_text(content, encoding="utf-8")
        return path

    def summary(self) -> str:
        """One line per skill, for injection into system prompts."""
        skills = self.list()
        if not skills:
            return "(no skills yet — create the first one when you learn a reusable procedure)"
        return "\n".join(f"- {s['name']}: {s['description']}" for s in skills)

    def _path_for(self, name: str) -> Optional[Path]:
        direct = self.root / name / "SKILL.md"
        if direct.exists():
            return direct
        for skill_md in self.root.glob("*/SKILL.md"):
            meta = _parse_frontmatter(skill_md.read_text(encoding="utf-8", errors="replace"))
            if meta.get("name") == name:
                return skill_md
        return None


def _parse_frontmatter(text: str) -> Dict[str, str]:
    match = re.match(r"\A---\s*\n(.*?)\n---\s*\n", text, re.DOTALL)
    if not match:
        return {}
    meta: Dict[str, str] = {}
    for line in match.group(1).splitlines():
        if ":" in line:
            key, _, value = line.partition(":")
            meta[key.strip()] = value.strip()
    return meta


def _strip_frontmatter(text: str) -> str:
    return re.sub(r"\A---\s*\n.*?\n---\s*\n", "", text, count=1, flags=re.DOTALL)
