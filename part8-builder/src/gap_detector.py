#!/usr/bin/env python3
"""
gap_detector.py - Reads MEMORY.md and identifies gaps meeting the threshold.

Gap format in MEMORY.md (one per line):
  gap:{type}:{count}
  e.g.  gap:echo-worker:4
        gap:pdf-worker:3
        gap:embed-worker:1

Returns gaps where count >= threshold (default 3).
"""

import argparse
import os
import re
import sys
from dataclasses import dataclass
from typing import List, Optional


GAP_PATTERN = re.compile(r"^gap:([^:]+):(\d+)\s*$", re.MULTILINE)
DEFAULT_THRESHOLD = 3


@dataclass
class Gap:
    gap_type: str
    count: int

    def __repr__(self):
        return f"Gap(type={self.gap_type!r}, count={self.count})"


def read_gaps(memory_path: str, threshold: int = DEFAULT_THRESHOLD) -> List[Gap]:
    """
    Parse MEMORY.md and return gaps that meet or exceed the threshold.
    Aggregates duplicate entries (sums counts for same type).
    """
    if not os.path.exists(memory_path):
        print(f"[gap_detector] MEMORY.md not found at {memory_path}", file=sys.stderr)
        return []

    with open(memory_path, "r", encoding="utf-8") as f:
        content = f.read()

    # Aggregate counts per type
    type_counts: dict = {}
    for m in GAP_PATTERN.finditer(content):
        gap_type = m.group(1).strip()
        count = int(m.group(2))
        type_counts[gap_type] = type_counts.get(gap_type, 0) + count

    gaps = [
        Gap(gap_type=t, count=c)
        for t, c in type_counts.items()
        if c >= threshold
    ]
    # Sort by count descending (most urgent first)
    gaps.sort(key=lambda g: g.count, reverse=True)
    return gaps


def highest_priority_gap(memory_path: str, threshold: int = DEFAULT_THRESHOLD) -> Optional[Gap]:
    """Return the single highest-count gap, or None if no gaps meet threshold."""
    gaps = read_gaps(memory_path, threshold)
    return gaps[0] if gaps else None


def main():
    parser = argparse.ArgumentParser(description="Detect capability gaps in MEMORY.md")
    parser.add_argument(
        "--memory-path",
        default=os.path.expanduser("~/.openclaw/workspace-builder/MEMORY.md"),
        help="Path to MEMORY.md file",
    )
    parser.add_argument(
        "--threshold",
        type=int,
        default=DEFAULT_THRESHOLD,
        help=f"Minimum count to qualify as a gap (default {DEFAULT_THRESHOLD})",
    )
    parser.add_argument(
        "--top",
        action="store_true",
        help="Print only the top-priority gap",
    )
    args = parser.parse_args()

    gaps = read_gaps(args.memory_path, args.threshold)

    if not gaps:
        print(f"[gap_detector] No gaps found meeting threshold={args.threshold}")
        sys.exit(0)

    if args.top:
        gap = gaps[0]
        print(f"[gap_detector] Top gap: type={gap.gap_type} count={gap.count}")
        print(f"gap:{gap.gap_type}:{gap.count}")
    else:
        print(f"[gap_detector] Found {len(gaps)} gap(s) meeting threshold={args.threshold}:")
        for gap in gaps:
            print(f"  gap:{gap.gap_type}:{gap.count}")

    sys.exit(0)


if __name__ == "__main__":
    main()
