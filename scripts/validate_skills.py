#!/usr/bin/env python3
"""Check every skills/*/SKILL.md against the Agent Skills spec (https://agentskills.io/specification).

No dependencies. Checks the frontmatter fields and limits from the spec, that `name`
matches the folder, the 500-line body guidance, and that relative file links resolve.
Exit code 1 on any error. Usage: python scripts/validate_skills.py [skills-dir]
"""
import re
import sys
from pathlib import Path

ALLOWED = {"name", "description", "license", "compatibility", "metadata", "allowed-tools"}
NAME_RE = re.compile(r"^[a-z0-9]+(-[a-z0-9]+)*$")
LINK_RE = re.compile(r"\]\(([^)#\s]+)(?:#[^)]*)?\)")


def unquote(v: str) -> str:
    v = v.strip()
    if len(v) >= 2 and v[0] == v[-1] and v[0] in "\"'":
        return v[1:-1]
    return v


def parse_frontmatter(text: str):
    if not text.startswith("---\n"):
        raise ValueError("SKILL.md must start with '---' YAML frontmatter")
    end = text.find("\n---\n", 4)
    if end == -1:
        raise ValueError("frontmatter is not closed with '---'")
    fields, current = {}, None
    for line in text[4:end].splitlines():
        if not line.strip() or line.lstrip().startswith("#"):
            continue
        if line.startswith((" ", "\t")):
            if current != "metadata":
                raise ValueError(f"unexpected indented line: {line!r}")
            k, sep, v = line.strip().partition(":")
            if not sep or not v.strip():
                raise ValueError(f"metadata entries must be 'key: string', got {line!r}")
            fields["metadata"][k.strip()] = unquote(v)
            continue
        k, sep, v = line.partition(":")
        if not sep:
            raise ValueError(f"not a 'key: value' line: {line!r}")
        current = k.strip()
        if current in fields:
            raise ValueError(f"duplicate field '{current}'")
        fields[current] = {} if current == "metadata" and not v.strip() else unquote(v)
    return fields, text[end + 5:]


def check(skill_dir: Path) -> list:
    errors = []
    md = skill_dir / "SKILL.md"
    if not md.is_file():
        return [f"{skill_dir}: missing SKILL.md"]
    text = md.read_text(encoding="utf-8").replace("\r\n", "\n")
    try:
        fm, body = parse_frontmatter(text)
    except ValueError as e:
        return [f"{md}: {e}"]

    for k in fm.keys() - ALLOWED:
        errors.append(f"unknown frontmatter field '{k}'")
    name = fm.get("name", "")
    if not name:
        errors.append("'name' is required")
    elif len(name) > 64 or not NAME_RE.match(name):
        errors.append(f"'name' {name!r} must be 1-64 chars of a-z, 0-9 and single hyphens, not at the ends")
    elif name != skill_dir.name:
        errors.append(f"'name' {name!r} must match the folder name {skill_dir.name!r}")
    desc = fm.get("description", "")
    if not desc:
        errors.append("'description' is required")
    elif len(desc) > 1024:
        errors.append(f"'description' is {len(desc)} chars (max 1024)")
    if "compatibility" in fm and not 1 <= len(fm["compatibility"]) <= 500:
        errors.append("'compatibility' must be 1-500 chars")
    if "metadata" in fm and not isinstance(fm["metadata"], dict):
        errors.append("'metadata' must be a map of string keys to string values")

    lines = body.count("\n") + 1
    if lines > 500:
        errors.append(f"body is {lines} lines; the spec recommends under 500 (move detail to references/)")
    for target in LINK_RE.findall(body):
        if re.match(r"^[a-z]+:", target):
            continue
        if not (skill_dir / target).exists():
            errors.append(f"broken relative link: {target}")
    return [f"{md}: {e}" for e in errors]


def main() -> int:
    root = Path(sys.argv[1] if len(sys.argv) > 1 else "skills")
    dirs = sorted(p for p in root.iterdir() if p.is_dir())
    errors = [e for d in dirs for e in check(d)]
    for e in errors:
        print(f"ERROR {e}")
    print(f"{len(dirs)} skill(s) checked, {len(errors)} error(s)")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
