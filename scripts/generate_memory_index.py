#!/usr/bin/env python3
"""
Regenerate index_all_auto.md from the frontmatter of every memory file.

Background: hand-curated category indexes drift — in the original setup they
covered only ~80% of memory files. Treating each file's frontmatter
(name / description / metadata.type) as the single source of truth, this script
mechanically lists every file grouped by type. The curated indexes stay as the
rich, selective layer; this file is the full-coverage safety net.

Usage:
  CLAUDE_MEMORY_DIR=~/.claude/projects/<project>/memory python3 generate_memory_index.py
  (schedule nightly via launchd / cron)
"""
import os
import re
import sys
from pathlib import Path

_env = os.environ.get("CLAUDE_MEMORY_DIR")
if not _env:
    sys.exit("Set CLAUDE_MEMORY_DIR to your memory directory "
             "(e.g. ~/.claude/projects/<project>/memory)")
MEMORY_DIR = Path(_env).expanduser()
if not MEMORY_DIR.is_dir():
    sys.exit(f"Not a directory: {MEMORY_DIR}")

OUTPUT = MEMORY_DIR / "index_all_auto.md"
SKIP_NAMES = {"MEMORY.md", "index_all_auto.md"}
SKIP_PREFIXES = ("index_", "MEMORY_archive", "MEMORY.md.bak")

TYPE_LABELS = {
    "feedback": "Feedback & lessons",
    "project": "Projects",
    "reference": "Reference",
    "user": "User profile",
    "memory": "Other",
}

# Non-standard types -> the 5 canonical buckets. Files are not rewritten;
# the alias is applied only while generating the index.
TYPE_ALIASES = {
    "infra": "reference",
    "correspondence": "project",
    "permanent": "reference",
    "decision": "reference",
    "setup-log": "reference",
    "meta-policy": "reference",
    "vision": "reference",
    "gotcha": "reference",
    "howto": "reference",
    "design": "reference",
    "plan": "reference",
}


def parse_frontmatter(text: str) -> dict:
    m = re.match(r"^---\n(.*?)\n---\n", text, re.S)
    if not m:
        return {}
    fm = m.group(1)
    out = {}
    name_m = re.search(r'^name:\s*"?(.*?)"?\s*$', fm, re.M)
    if name_m:
        out["name"] = name_m.group(1).strip()
    desc_m = re.search(r'^description:\s*"?(.*?)"?\s*$', fm, re.M)
    if desc_m:
        out["description"] = desc_m.group(1).strip()
    type_m = re.search(r"^\s*type:\s*(\S+)\s*$", fm, re.M)
    if type_m:
        out["type"] = type_m.group(1).strip()
    if re.search(r"^\s*private:\s*(true|yes)\s*$", fm, re.M | re.I):
        out["private"] = True
    return out


def first_heading(text: str) -> str:
    body = re.sub(r"^---\n.*?\n---\n", "", text, count=1, flags=re.S)
    m = re.search(r"^#+\s*(.+)$", body, re.M)
    return m.group(1).strip() if m else ""


def main():
    entries_by_type = {}
    uncategorized = []
    total = 0

    for f in sorted(MEMORY_DIR.glob("*.md")):
        if f.name in SKIP_NAMES or f.name.startswith(SKIP_PREFIXES):
            continue
        if f.is_symlink():  # refuse reads outside the memory root via symlinks
            continue
        total += 1
        try:
            text = f.read_text(encoding="utf-8", errors="ignore")
        except OSError:
            continue
        fm = parse_frontmatter(text)
        if fm.get("private"):  # `private: true` files never enter any index
            continue
        desc = fm.get("description") or first_heading(text) or "(missing description)"
        ftype = fm.get("type", "")
        ftype = TYPE_ALIASES.get(ftype, ftype)
        line = f"- [{f.stem}]({f.name}) — {desc[:150]}"
        if ftype in TYPE_LABELS:
            entries_by_type.setdefault(ftype, []).append(line)
        else:
            uncategorized.append(line)

    lines = [
        "# Full index (auto-generated, complete coverage)",
        "",
        "> Generated from frontmatter. Complements the curated category indexes "
        "as a safety net. Do not edit by hand — regeneration overwrites this file.",
        f"> Total files: {total}",
        "",
    ]
    for ftype, label in TYPE_LABELS.items():
        items = entries_by_type.get(ftype, [])
        if not items:
            continue
        lines.append(f"## {label} ({len(items)})")
        lines.append("")
        lines.extend(items)
        lines.append("")

    if uncategorized:
        lines.append(f"## Untyped / missing frontmatter ({len(uncategorized)})")
        lines.append("")
        lines.extend(uncategorized)
        lines.append("")

    if OUTPUT.is_symlink():  # never clobber a file outside the root via a symlinked target
        sys.exit(f"Refusing to write through a symlink: {OUTPUT}")
    tmp = OUTPUT.with_name(OUTPUT.name + ".tmp")
    tmp.write_text("\n".join(lines), encoding="utf-8")
    os.replace(tmp, OUTPUT)
    print(f"generated {OUTPUT} ({total} files, {len(uncategorized)} uncategorized)")


if __name__ == "__main__":
    main()
