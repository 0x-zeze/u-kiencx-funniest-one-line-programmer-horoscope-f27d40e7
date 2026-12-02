#!/usr/bin/env python3
"""Emit the winning one-line programmer horoscope entry."""

import os
from pathlib import Path

# Written verbatim to /output/entry.txt and $MAKEFUN_OUTPUT_DIR/entry.txt when set.
ENTRY = (
    "Libra: Someone you admire shows boundless faith in your judgment today, "
    "approving your 800-line payments PR eleven seconds after you open it."
)


def write_entry(path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(ENTRY, encoding="utf-8")


def main() -> None:
    targets = [Path("/output/entry.txt")]
    output_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "").strip()
    if output_dir:
        targets.append(Path(output_dir) / "entry.txt")

    for target in targets:
        write_entry(target)


if __name__ == "__main__":
    main()
