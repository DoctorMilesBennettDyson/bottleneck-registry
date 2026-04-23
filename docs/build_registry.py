"""
Parse ../bottleneck_registry.md → assets/registry_data.js
Also sync paper PDF/MD/BIB and figures into docs/ for self-contained deploy.

Run after editing:
  ../bottleneck_registry.md
  ../papers/paper_02_asic_projection/*

Output: assets/registry_data.js (consumed by registry.js).
"""

from __future__ import annotations
import json
import re
import shutil
from pathlib import Path

DOCS = Path(__file__).resolve().parent
ROOT = DOCS.parent
SRC_REGISTRY = ROOT / "bottleneck_registry.md"
PAPER02_DIR = ROOT / "papers" / "paper_02_asic_projection"

OUT_DATA = DOCS / "assets" / "registry_data.js"
FIG_DST = DOCS / "assets" / "figures"

ENTRY_RE = re.compile(r"^## (B\d+) — (.+?)$", re.MULTILINE)
YAML_RE = re.compile(r"```yaml\n(.*?)```", re.DOTALL)


def parse_yaml_simple(block: str) -> dict:
    """Minimal YAML parser sufficient for the registry schema.
    Handles scalars, inline lists, multiline lists of strings, and lists
    of nested mappings (sub-keys indented under each `- key:`)."""
    data: dict = {}
    lines = block.splitlines()
    i = 0
    while i < len(lines):
        line = lines[i].rstrip()
        if not line.strip() or line.lstrip().startswith("#"):
            i += 1
            continue
        m = re.match(r"^([a-z_][a-z0-9_]*):\s*(.*)$", line)
        if not (m and not line.startswith(" ")):
            i += 1
            continue
        key, val = m.group(1), m.group(2).strip()
        if val:
            if val.startswith("[") and val.endswith("]"):
                inner = val[1:-1]
                data[key] = [strip_quotes(x.strip()) for x in inner.split(",") if x.strip()]
            else:
                data[key] = coerce(strip_quotes(val))
            i += 1
            continue
        items: list = []
        j = i + 1
        while j < len(lines):
            sub = lines[j]
            if not sub.strip():
                j += 1
                continue
            if not sub.startswith(" "):
                break
            stripped = sub.lstrip()
            if stripped.startswith("- "):
                body = stripped[2:].strip()
                if body.startswith("{") and body.endswith("}"):
                    items.append(parse_inline_dict(body))
                    j += 1
                    continue
                m2 = re.match(r"^([a-z_][a-z0-9_]*):\s*(.*)$", body)
                if m2:
                    obj: dict = {m2.group(1): strip_quotes(m2.group(2).strip())}
                    j += 1
                    while j < len(lines):
                        nxt = lines[j]
                        if not nxt.strip() or not nxt.startswith(" "):
                            break
                        if nxt.lstrip().startswith("- ") or not nxt.startswith("    "):
                            break
                        m3 = re.match(r"^\s+([a-z_][a-z0-9_]*):\s*(.*)$", nxt)
                        if not m3:
                            break
                        obj[m3.group(1)] = strip_quotes(m3.group(2).strip())
                        j += 1
                    items.append(obj)
                else:
                    items.append(strip_quotes(body))
                    j += 1
            else:
                j += 1
        data[key] = items
        i = j
    return data


def parse_inline_dict(s: str) -> dict:
    inner = s[1:-1]
    out: dict = {}
    parts = re.findall(r'(\w+)\s*:\s*(?:"([^"]*)"|([^,}]+))', inner)
    for key, qval, uval in parts:
        out[key] = strip_quotes((qval if qval else uval).strip())
    return out


def strip_quotes(s: str) -> str:
    if len(s) >= 2 and s[0] == s[-1] and s[0] in ('"', "'"):
        return s[1:-1]
    return s


def coerce(s: str):
    if s.isdigit():
        return int(s)
    return s


def parse_registry(path: Path) -> list[dict]:
    text = path.read_text(encoding="utf-8")
    entries: list[dict] = []
    headers = [(m.start(), m.group(1), m.group(2)) for m in ENTRY_RE.finditer(text)]
    for idx, (start, bid, name) in enumerate(headers):
        end = headers[idx + 1][0] if idx + 1 < len(headers) else len(text)
        section = text[start:end]
        yaml_match = YAML_RE.search(section)
        if not yaml_match:
            continue
        meta = parse_yaml_simple(yaml_match.group(1))
        body_after_yaml = section[yaml_match.end():]
        body_after_yaml = re.split(r"\n---\s*$", body_after_yaml, maxsplit=1)[0]
        body_after_yaml = re.sub(r"\n---\n.*$", "", body_after_yaml, flags=re.DOTALL).strip()
        meta["id"] = meta.get("id", bid)
        meta["name"] = meta.get("name", name)
        meta["body_html"] = simple_md_to_html(body_after_yaml)
        entries.append(meta)
    return entries


def simple_md_to_html(md: str) -> str:
    html = md
    html = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", html)
    html = re.sub(r"\*(.+?)\*", r"<em>\1</em>", html)
    paragraphs = [f"<p>{p.strip()}</p>" for p in html.split("\n\n") if p.strip()]
    return "\n".join(paragraphs)


def sync_paper_assets() -> None:
    """Copy paper, PDF, bib, figures, and registry copy into docs/."""
    FIG_DST.mkdir(parents=True, exist_ok=True)
    fig_src = PAPER02_DIR / "figures"
    if fig_src.exists():
        for png in fig_src.glob("*.png"):
            shutil.copy2(png, FIG_DST / png.name)
    md = PAPER02_DIR / "Paper_02_ASIC_LLM_Projection.md"
    if md.exists():
        shutil.copy2(md, DOCS / "paper.md")
    pdf = PAPER02_DIR / "Paper_02_ASIC_LLM_Projection.pdf"
    if pdf.exists():
        shutil.copy2(pdf, DOCS / "paper.pdf")
    bib = PAPER02_DIR / "references.bib"
    if bib.exists():
        shutil.copy2(bib, DOCS / "references.bib")
    if SRC_REGISTRY.exists():
        shutil.copy2(SRC_REGISTRY, DOCS / "bottleneck_registry.md")


def main() -> None:
    entries = parse_registry(SRC_REGISTRY)
    OUT_DATA.parent.mkdir(parents=True, exist_ok=True)
    js = "// auto-generated by build_registry.py - do not hand-edit\n"
    js += f"window.REGISTRY_ENTRIES = {json.dumps(entries, indent=2, ensure_ascii=False)};\n"
    js += f"window.REGISTRY_GENERATED_AT = '{__import__('datetime').datetime.now().isoformat(timespec='seconds')}';\n"
    OUT_DATA.write_text(js, encoding="utf-8")
    sync_paper_assets()
    print(f"wrote {OUT_DATA} ({len(entries)} entries)")
    print(f"synced paper -> {DOCS}/paper.md, paper.pdf, references.bib")
    print(f"synced figures -> {FIG_DST}")


if __name__ == "__main__":
    main()
