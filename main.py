#!/usr/bin/env python3
"""Write one original office-life joke in exactly one sentence to
$MAKEFUN_OUTPUT_DIR/entry.txt.

The joke is a single sentence of 117 characters (under the 200-character
limit), with no trailing newline. Deterministic: the same bytes are
written on every run.

Usage:
    MAKEFUN_OUTPUT_DIR=./output python3 main.py
    python3 main.py --check    # validate, write to a temp dir, verify, print PASS
    python3 main.py --twice    # write twice, confirm byte-identical output

Before writing anything, main() runs a runtime self-check on the joke
(exactly one sentence, 1-199 chars, UTF-8, no trailing newline) and exits
non-zero with a clear error if the gate ever fails.
"""

import argparse
import os
import sys
import tempfile
import unicodedata
from pathlib import Path

# One-sentence office joke: the daily standup, where everyone stands up
# to prove they spent the week sitting down doing nothing. 117 characters,
# ASCII, one sentence, no filler.
JOKE = (
    "Our daily standup is fifteen minutes of everyone standing up to prove "
    "they spent the week sitting down doing nothing."
)

MAX_CHARS = 199


def validate(text: str) -> None:
    """Raise ValueError unless text is a valid single-sentence joke."""
    if not isinstance(text, str):
        raise ValueError("joke must be a string")
    if not text:
        raise ValueError("joke must not be empty")
    if text.strip() == "":
        raise ValueError("joke must not be only whitespace")
    if len(text) > MAX_CHARS:
        raise ValueError(
            f"joke is {len(text)} characters, over the {MAX_CHARS} limit"
        )
    if text != text.strip():
        raise ValueError("joke must not have leading or trailing whitespace")
    if "\n" in text or "\r" in text:
        raise ValueError("joke must be a single line")
    if text.count(".") != 1 or not text.endswith("."):
        raise ValueError("joke must be exactly one sentence")
    for ch in text:
        # No control/format characters (C0, C1, surrogates, etc.).
        if unicodedata.category(ch).startswith("C"):
            raise ValueError(f"joke contains control character U+{ord(ch):04X}")
        # Only a plain space may separate words: no tabs, no-break spaces,
        # line/paragraph separators or other Unicode whitespace.
        if ch.isspace() and ch != " ":
            raise ValueError(f"joke contains whitespace U+{ord(ch):04X}")
    # Must round-trip as UTF-8.
    text.encode("utf-8")


def self_check() -> bytes:
    """Runtime gate: validate JOKE and return its exact UTF-8 bytes.

    Checks exactly one sentence, 1-199 characters, valid UTF-8 and no
    trailing newline, before any file is written. Raises ValueError with a
    clear message if the joke ever violates the gate.
    """
    validate(JOKE)
    data = JOKE.encode("utf-8")
    if len(data) == 0:
        raise ValueError("self-check failed: joke encodes to zero bytes")
    if data.endswith(b"\n"):
        raise ValueError("self-check failed: joke must not end with a newline")
    if len(JOKE) < 1 or len(JOKE) > MAX_CHARS:
        raise ValueError(
            f"self-check failed: joke is {len(JOKE)} characters, "
            f"must be 1-{MAX_CHARS}"
        )
    return data


def output_path() -> Path:
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR") or "/output"
    return Path(out_dir) / "entry.txt"


def write_entry(path: Path) -> bytes:
    """Validate the joke, write it with no trailing newline, and verify
    the bytes on disk match exactly. Returns the bytes written."""
    validate(JOKE)
    data = JOKE.encode("utf-8")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(data)
    on_disk = path.read_bytes()
    if on_disk != data:
        raise ValueError("verification failed: bytes on disk differ from joke")
    return data


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--check",
        action="store_true",
        help="validate, write to a temp dir, verify, print PASS",
    )
    parser.add_argument(
        "--twice",
        action="store_true",
        help="write twice and confirm byte-identical output",
    )
    args = parser.parse_args(argv)

    # Runtime self-check first: never write anything if the joke violates
    # the gate. A failure is a clean non-zero exit with a clear error.
    try:
        self_check()
    except ValueError as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2

    if args.check:
        with tempfile.TemporaryDirectory() as tmp:
            data = write_entry(Path(tmp) / "entry.txt")
        print(f"PASS: {len(JOKE)} chars, {len(data)} bytes")
        return 0

    if args.twice:
        with tempfile.TemporaryDirectory() as tmp:
            first = write_entry(Path(tmp) / "entry.txt")
            second = write_entry(Path(tmp) / "entry.txt")
        if first != second:
            raise ValueError("non-deterministic output: two runs differ")
        print(f"PASS: deterministic, {len(JOKE)} chars, {len(first)} bytes")
        return 0

    data = write_entry(output_path())
    print(f"Wrote {len(JOKE)} chars ({len(data)} bytes) to {output_path()}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
