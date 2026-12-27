#!/usr/bin/env python3
"""Report upstream Ladybird changes that may affect the NexatrodeOS port."""

import argparse
import json
import re
import subprocess
from pathlib import Path

from generate import ROOT

HERE = Path(__file__).resolve().parent
PREPARE = HERE / "prepare.py"
AREAS = {
    "parser": ("Libraries/LibWeb/HTML/Parser", "Libraries/LibWeb/HTML/HTMLParser"),
    "dom": ("Libraries/LibWeb/DOM", "Libraries/LibWeb/HTML"),
    "layout": ("Libraries/LibWeb/Layout", "Libraries/LibWeb/CSS"),
    "painting": ("Libraries/LibWeb/Painting", "Libraries/LibCompositing", "Libraries/LibGfx"),
    "javascript": ("Libraries/LibJS",),
    "runtime": ("Libraries/LibCore", "Libraries/LibGC", "Libraries/LibThreading", "AK"),
}


def git(source: Path, *args: str) -> str:
    return subprocess.check_output(["git", "-C", str(source), *args], text=True).strip()


def current_pin() -> str:
    source = PREPARE.read_text()
    match = re.search(r"^PIN\s*=\s*['\"]([0-9a-f]{40})['\"]", source, re.MULTILINE)
    if not match:
        raise RuntimeError(f"could not find the single upstream PIN in {PREPARE}")
    return match.group(1)


def paths_changed(source: Path, pin: str, target: str, paths: tuple[str, ...]) -> list[str]:
    output = git(source, "diff", "--name-only", "--no-renames", pin, target, "--", *paths)
    return [line for line in output.splitlines() if line]


def commits_touching(source: Path, pin: str, target: str, paths: tuple[str, ...], limit: int) -> list[str]:
    output = git(source, "log", f"--max-count={limit}", "--format=%h %cs %s", f"{pin}..{target}", "--", *paths)
    return [line for line in output.splitlines() if line]


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, default=Path.home() / "github/ladybird",
                        help="local Ladybird Git checkout; this command does not fetch")
    parser.add_argument("--target", default="origin/master",
                        help="local ref to compare with the current pin (default: origin/master)")
    parser.add_argument("--commit-limit", type=int, default=8,
                        help="maximum relevant commit subjects shown per area")
    parser.add_argument("--json", action="store_true", help="emit machine-readable JSON")
    args = parser.parse_args()
    source = args.source.expanduser().resolve()
    if args.commit_limit < 0:
        parser.error("--commit-limit must be non-negative")

    pin = current_pin()
    pin = git(source, "rev-parse", "--verify", f"{pin}^{{commit}}")
    target = git(source, "rev-parse", "--verify", f"{args.target}^{{commit}}")
    ancestry = subprocess.run(["git", "-C", str(source), "merge-base", "--is-ancestor", pin, target], check=False)
    if ancestry.returncode == 1:
        raise RuntimeError(f"candidate {target} is not a descendant of pinned commit {pin}; review branch divergence separately")
    if ancestry.returncode != 0:
        raise RuntimeError(f"git merge-base failed with status {ancestry.returncode}")

    distance = int(git(source, "rev-list", "--count", f"{pin}..{target}"))
    report = {
        "source": str(source),
        "pin": {"commit": pin, "date": git(source, "show", "-s", "--format=%cs", pin),
                "subject": git(source, "show", "-s", "--format=%s", pin)},
        "target": {"ref": args.target, "commit": target,
                   "date": git(source, "show", "-s", "--format=%cs", target),
                   "subject": git(source, "show", "-s", "--format=%s", target)},
        "commits_ahead": distance,
        "areas": {},
    }
    for area, paths in AREAS.items():
        files = paths_changed(source, pin, target, paths)
        report["areas"][area] = {
            "paths": list(paths),
            "changed_file_count": len(files),
            "changed_files": files[:80],
            "files_truncated": len(files) > 80,
            "recent_commits": commits_touching(source, pin, target, paths, args.commit_limit),
        }

    if args.json:
        print(json.dumps(report, indent=2))
        return

    print(f"Pinned: {pin[:12]} ({report['pin']['date']}) {report['pin']['subject']}")
    print(f"Target: {target[:12]} ({report['target']['date']}) {report['target']['subject']}")
    print(f"Commits ahead: {distance}")
    for area, details in report["areas"].items():
        print(f"\n{area}: {details['changed_file_count']} changed files")
        for commit in details["recent_commits"]:
            print(f"  {commit}")
        if details["files_truncated"]:
            print("  (changed-file list truncated to first 80 paths; use --json for structured output)")


if __name__ == "__main__":
    main()
