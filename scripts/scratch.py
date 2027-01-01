#!/usr/bin/env python3
"""Configure scratch storage and isolate one Issue or command at a time."""

import argparse
import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path

from runtime_config import ConfigError, read_json, require_issue_python, write_json


def settings_file() -> Path:
    if os.name == "nt":
        base = Path(os.environ.get("LOCALAPPDATA") or Path.home() / "AppData/Local")
    else:
        base = Path(os.environ.get("XDG_CONFIG_HOME") or Path.home() / ".config")
    return base / "issue-to-merge" / "scratch.json"


def directory(value: str) -> Path:
    if not isinstance(value, str) or not value.strip():
        raise ConfigError("a scratch directory is required")
    path = Path(value).expanduser()
    if not path.is_absolute() or ".." in path.parts or path == path.parent:
        raise ConfigError("choose an absolute directory below a volume root")
    skill = Path(__file__).resolve().parents[1]
    if path.resolve() != path or path == Path.home() or path.is_relative_to(skill):
        raise ConfigError("choose a dedicated physical directory outside the skill")
    if any((folder / ".git").exists() for folder in (path, *path.parents)):
        raise ConfigError("choose a scratch directory outside Git checkouts")
    return path


def setup(root: str | None) -> Path:
    config = settings_file()
    if root is None and config.exists():
        return directory(read_json(config, "scratch settings").get("root"))
    require_issue_python()
    if root is None:
        print("Where should Issue temporary files go? Enter an absolute directory:", file=sys.stderr)
        root = input()
    path = directory(root)
    path.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryFile(dir=path) as probe:
        probe.write(b"ok")
        probe.flush()
    write_json(config, {"root": str(path)})
    return path


def new_task(repo: str, issue: int) -> Path:
    require_issue_python()
    if not settings_file().exists() and not sys.stdin.isatty():
        raise ConfigError("run scratch.py setup to choose a scratch directory first")
    root = setup(None)
    if not root.is_dir():
        raise ConfigError("configured scratch directory unavailable")
    parts = repo.split("/")
    if issue < 1 or len(parts) != 2 or any(
        not re.fullmatch(r"[\w.-]+", p) or p.endswith(".") for p in parts
    ):
        raise ConfigError("expected owner/repo and a positive Issue number")
    parent = directory(str(root.joinpath(*parts, f"issue-{issue}")))
    parent.mkdir(parents=True, exist_ok=True)
    return Path(tempfile.mkdtemp(prefix="task-", dir=parent))


def run(task: str, role: str, command: list[str]) -> int:
    path = directory(task)
    if not (
        path.is_dir()
        and re.fullmatch(r"task-[\w-]+", path.name)
        and re.fullmatch(r"issue-[1-9]\d*", path.parent.name)
    ):
        raise ConfigError("expected an existing assigned Issue task directory")
    if not command or not re.fullmatch(r"[a-zA-Z0-9][\w-]*", role):
        raise ConfigError("expected a role and a command")
    work = tempfile.mkdtemp(prefix=f"{role}-", dir=path)
    print(f"Issue scratch: {work}", file=sys.stderr, flush=True)
    tmp = Path(work) / "tmp"
    tmp.mkdir()
    env = dict(os.environ, CODEX_ISSUE_RUN=work, TMPDIR=str(tmp), TMP=str(tmp), TEMP=str(tmp))
    return subprocess.run(command, env=env).returncode


def main() -> int:
    cli = argparse.ArgumentParser(description=__doc__)
    commands = cli.add_subparsers(dest="action", required=True)
    init = commands.add_parser("setup", help="ask once, or explicitly set a new root")
    init.add_argument("--root")
    task = commands.add_parser("new", help="allocate once for a new Issue task")
    task.add_argument("repo")
    task.add_argument("issue", type=int)
    child = commands.add_parser("run", help="launch a command in the current checkout")
    child.add_argument("task")
    child.add_argument("role")
    child.add_argument("command", nargs=argparse.REMAINDER)
    args = cli.parse_args()
    try:
        if args.action == "setup":
            print(setup(args.root))
        elif args.action == "new":
            print(new_task(args.repo, args.issue))
        else:
            return run(args.task, args.role, args.command)
    except (ConfigError, EOFError, OSError, RuntimeError) as exc:
        cli.error(str(exc))
    return 0


if __name__ == "__main__":
    sys.exit(main())
