"""
One-shot script: backfill v0.2 schema fields (estimated_unlock_value, depends_on,
contributors, review_cadence_days) into B1-B15 of bottleneck_registry.md.

Idempotent: re-running is a no-op (skips entries already at v0.2).
"""

from __future__ import annotations
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
REGISTRY = ROOT / "bottleneck_registry.md"

BACKFILL = {
    "B1": {
        "estimated_unlock_value": "10-50x decode throughput on memory-bound workloads",
        "depends_on": ["B4", "B11"],
        "review_cadence_days": 90,
    },
    "B2": {
        "estimated_unlock_value": "5-10x context length at fixed memory; or 4-8x concurrent streams",
        "depends_on": ["B11"],
        "review_cadence_days": 90,
    },
    "B3": {
        "estimated_unlock_value": "2-3x effective throughput on MoE deployments",
        "depends_on": [],
        "review_cadence_days": 120,
    },
    "B4": {
        "estimated_unlock_value": "~2x throughput per bit-halving below FP8 (FP8->FP4->FP2 sequence)",
        "depends_on": [],
        "review_cadence_days": 90,
    },
    "B5": {
        "estimated_unlock_value": "Enables single-namespace serving of >1T-param models without latency penalty",
        "depends_on": ["B11"],
        "review_cadence_days": 120,
    },
    "B6": {
        "estimated_unlock_value": "2-10x cost reduction on reasoning queries (subsumed by B16 in reasoning-model regime)",
        "depends_on": ["B16"],
        "review_cadence_days": 60,
    },
    "B7": {
        "estimated_unlock_value": "2-4x goodput improvement at fixed SLA",
        "depends_on": [],
        "review_cadence_days": 120,
    },
    "B8": {
        "estimated_unlock_value": "Unlocks competitive entry of non-NVIDIA accelerators; reduces port-time 10-100x",
        "depends_on": ["B15"],
        "review_cadence_days": 180,
    },
    "B9": {
        "estimated_unlock_value": "Removes the hard ceiling on hyperscaler compute growth post-2027",
        "depends_on": [],
        "review_cadence_days": 180,
    },
    "B10": {
        "estimated_unlock_value": "Enables 2 kW+ per node deployments at standard datacenter PUE",
        "depends_on": [],
        "review_cadence_days": 180,
    },
    "B11": {
        "estimated_unlock_value": "Preserves silicon optionality across architecture transitions (dense->MoE->SSM->?)",
        "depends_on": [],
        "review_cadence_days": 180,
    },
    "B12": {
        "estimated_unlock_value": "Enables 1M+ token context at production cost",
        "depends_on": ["B2"],
        "review_cadence_days": 90,
    },
    "B13": {
        "estimated_unlock_value": "Per-tenant model customization at hyperscaler unit economics",
        "depends_on": ["B1"],
        "review_cadence_days": 120,
    },
    "B14": {
        "estimated_unlock_value": "Restores comparability of vendor claims; reduces market-friction across procurement decisions",
        "depends_on": [],
        "review_cadence_days": 90,
    },
    "B15": {
        "estimated_unlock_value": "Engineer-time saving 10-100x on training-to-inference porting",
        "depends_on": ["B8"],
        "review_cadence_days": 180,
    },
}

CONTRIBUTORS_LINE = '  - {name: "Pablo L. Rainieri", contribution: "author"}'

ENTRY_RE = re.compile(r"^## (B\d+) — ", re.MULTILINE)
YAML_RE = re.compile(r"```yaml\n(.*?)```", re.DOTALL)


def render_yaml_addition(spec: dict) -> str:
    """Render the four new fields in canonical YAML."""
    deps = spec["depends_on"]
    deps_str = "[" + ", ".join(deps) + "]" if deps else "[]"
    return (
        f'estimated_unlock_value: "{spec["estimated_unlock_value"]}"\n'
        f'depends_on: {deps_str}\n'
        f'contributors:\n{CONTRIBUTORS_LINE}\n'
        f'review_cadence_days: {spec["review_cadence_days"]}\n'
    )


def main() -> int:
    text = REGISTRY.read_text(encoding="utf-8")

    headers = list(ENTRY_RE.finditer(text))
    headers_with_end = []
    for i, h in enumerate(headers):
        end = headers[i + 1].start() if i + 1 < len(headers) else len(text)
        headers_with_end.append((h.group(1), h.start(), end))

    changes = 0
    skipped = 0
    new_text_parts = []
    cursor = 0

    for bid, start, end in headers_with_end:
        if bid not in BACKFILL:
            continue
        section = text[start:end]
        if "estimated_unlock_value:" in section:
            skipped += 1
            continue

        ymatch = YAML_RE.search(section)
        if not ymatch:
            print(f"  [warn] no yaml block in {bid}, skipping")
            continue

        yaml_body = ymatch.group(1)
        new_yaml = yaml_body.rstrip() + "\n" + render_yaml_addition(BACKFILL[bid])
        section_modified = section[:ymatch.start()] + "```yaml\n" + new_yaml + "```" + section[ymatch.end():]

        new_text_parts.append(text[cursor:start])
        new_text_parts.append(section_modified)
        cursor = end
        changes += 1

    new_text_parts.append(text[cursor:])
    new_text = "".join(new_text_parts)

    if changes:
        REGISTRY.write_text(new_text, encoding="utf-8")
        print(f"  backfilled {changes} entries (B1-B15 missing v0.2 fields)")
    if skipped:
        print(f"  skipped {skipped} entries already at v0.2")
    return 0


if __name__ == "__main__":
    sys.exit(main())
