#!/usr/bin/env python3
"""Verify main.py output validity, dual-path writing, and determinism."""

import os
from pathlib import Path
import subprocess
import sys
import tempfile


REPO_DIR = Path(__file__).resolve().parent
MAIN_PATH = REPO_DIR / "main.py"
DEFAULT_OUTPUT = Path("/output/entry.txt")
MIN_CHARS = 1
MAX_CHARS = 159


def fail(message: str) -> None:
    print(f"FAIL: {message}", file=sys.stderr)
    sys.exit(1)


def validate_entry(path: Path) -> bytes:
    if not path.is_file():
        fail(f"Output file does not exist: {path}")

    raw = path.read_bytes()
    try:
        text = raw.decode("utf-8")
    except UnicodeDecodeError as exc:
        fail(f"Output file is not valid UTF-8 ({path}): {exc}")

    if not (MIN_CHARS <= len(text) <= MAX_CHARS):
        fail(
            f"Output length must be {MIN_CHARS}-{MAX_CHARS} characters, "
            f"got {len(text)} ({path})"
        )

    if not text.strip():
        fail(f"Output file is blank or whitespace-only: {path}")

    body = text[:-1] if text.endswith("\n") else text
    if "\n" in body or "\r" in body:
        fail(f"Output file must be a single line: {path}")

    return raw


def run_main(output_dir: Path | None) -> tuple[bytes, bytes | None]:
    if DEFAULT_OUTPUT.exists():
        DEFAULT_OUTPUT.unlink()

    env = os.environ.copy()
    if output_dir is None:
        env.pop("MAKEFUN_OUTPUT_DIR", None)
    else:
        env["MAKEFUN_OUTPUT_DIR"] = str(output_dir)

    result = subprocess.run(
        [sys.executable, str(MAIN_PATH)],
        cwd=str(REPO_DIR),
        env=env,
        capture_output=True,
        text=True,
        timeout=30,
    )
    if result.returncode != 0:
        fail(
            f"main.py exited with code {result.returncode}\n"
            f"stdout: {result.stdout}\n"
            f"stderr: {result.stderr}"
        )

    default_bytes = validate_entry(DEFAULT_OUTPUT)
    env_bytes = None
    if output_dir is not None:
        env_output = output_dir / "entry.txt"
        env_bytes = validate_entry(env_output)
        if env_bytes != default_bytes:
            fail(
                f"Output mismatch between {DEFAULT_OUTPUT} and {env_output}: "
                f"{default_bytes!r} != {env_bytes!r}"
            )

    return default_bytes, env_bytes


def main() -> None:
    if not MAIN_PATH.is_file():
        fail(f"Entrypoint does not exist: {MAIN_PATH}")

    with tempfile.TemporaryDirectory(prefix="makefun_run1_") as dir1, tempfile.TemporaryDirectory(
        prefix="makefun_run2_"
    ) as dir2:
        run1_default, run1_env = run_main(Path(dir1))
        run2_default, run2_env = run_main(Path(dir2))

    if run1_default != run2_default or run1_env != run2_env:
        fail(
            "Non-deterministic output across two runs: "
            f"{run1_default!r} != {run2_default!r}"
        )

    run3_default, _ = run_main(None)
    if run3_default != run1_default:
        fail(
            "Output differed when MAKEFUN_OUTPUT_DIR was unset: "
            f"{run3_default!r} != {run1_default!r}"
        )

    decoded = run1_default.decode("utf-8")
    print(
        f"PASS: verified {MAIN_PATH.name} ({len(decoded)} chars, "
        f"{len(run1_default)} bytes, dual output and determinism OK)"
    )


if __name__ == "__main__":
    main()
