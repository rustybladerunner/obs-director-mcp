#!/usr/bin/env python3
"""Taste guard: keeps the local taste/ folder out of git and, when a local
banned-name list exists, fails if any tracked file mentions one of its names.
See taste.example/README.md. Standard library only."""
import os
import re
import subprocess
import sys


def main() -> int:
    root = subprocess.check_output(["git", "rev-parse", "--show-toplevel"], text=True).strip()
    tracked = [p for p in subprocess.check_output(["git", "ls-files", "-z"], cwd=root, text=True).split("\0") if p]
    failed = False

    tracked_taste = [p for p in tracked if p == "taste" or p.startswith("taste/")]
    if tracked_taste:
        failed = True
        print(f"taste-guard: {len(tracked_taste)} file(s) under taste/ are tracked by git:", file=sys.stderr)
        for p in tracked_taste[:20]:
            print(f"  {p}", file=sys.stderr)
        print("  Run: git rm -r --cached taste", file=sys.stderr)

    list_path = os.path.join(root, "taste", "banned.txt")
    if not os.path.exists(list_path):
        print("taste-guard: taste/banned.txt not found, skipping the name check.")
    else:
        patterns = []
        with open(list_path, encoding="utf-8") as fh:
            for line in fh:
                line = line.strip()
                if not line or line.startswith("#"):
                    continue
                if len(line) > 2 and line.startswith("/") and line.endswith("/"):
                    patterns.append((line, re.compile(line[1:-1], re.I)))
                else:
                    patterns.append((line, re.compile(re.escape(line), re.I)))
        hits = 0
        for rel in tracked:
            if rel.startswith("taste/") or rel.startswith("taste.example/"):
                continue
            path = os.path.join(root, rel)
            try:
                if not os.path.isfile(path) or os.path.getsize(path) > 2 * 1024 * 1024:
                    continue
                with open(path, "rb") as fh:
                    data = fh.read()
            except OSError:
                continue
            if b"\0" in data[:8000]:
                continue
            for i, text in enumerate(data.decode("utf-8", "replace").splitlines(), 1):
                for label, rx in patterns:
                    if rx.search(text) or rx.search(rel):
                        hits += 1
                        if hits <= 50:
                            print(f"taste-guard: {rel}:{i} mentions a banned name ({label})", file=sys.stderr)
                        break
        if hits:
            failed = True
            print(f"taste-guard: {hits} line(s) mention names from taste/banned.txt.", file=sys.stderr)
        else:
            print(f"taste-guard: no banned names found ({len(patterns)} checked).")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
