# Temporary storage for Issue tasks

## Install or upgrade

During interactive installation, ask in the customer's language where to keep
temporary files for all Issue tasks on this device. Explain that runs can be
large. Suggest a writable, private directory outside the checkout, evidence
directory and skill installation. Let the customer choose an absolute path.
Do not infer a drive or silently select a system temp directory.

From the installed skill directory, use the interactive command:

    python scripts/scratch.py setup

If the installer only copies files, handle setup at the start of the first
authorized Issue workflow. Check for the saved setting before asking. When
working through chat, ask alongside any first-use runtime questions and pass
the customer's answer as a single argument:

    python scripts/scratch.py setup --root "<chosen-directory>"

This command probes write access and saves only the storage choice. The file
is `%LOCALAPPDATA%\issue-to-merge\scratch.json` on Windows and
`$XDG_CONFIG_HOME/issue-to-merge/scratch.json` on Unix (default
`~/.config/issue-to-merge/scratch.json`). A repeat `setup` prints the saved
choice. Use `--root` again only for an explicit change. Keep the setting private
and outside version control. A saved runtime selection does not imply a
scratch choice. If the location is unavailable, restore access or ask for
another location before starting affected work.

## Dispatch and run

After duplicate-work checks, allocate once for a **new** Issue. Use the actual
repository slug and number. Run helpers by absolute path from the checkout.
Pass the printed path verbatim to the manager. Keep it beside the state file
in `test-resources.md` along with ownership, evidence locations and run results.
Retries, later review rounds and resumptions keep the original assignment.
Leave pre-existing tasks without an assignment on their original policy.

    python <skill>/scripts/scratch.py new owner/repo 123
    python <skill>/scripts/scratch.py run "<assigned-task>" reviewer -- python -m pytest -p no:cacheprovider

The layout is `<chosen-directory>/<owner>/<repo>/issue-<number>/task-<id>/<role>-<id>`.
Every invocation gets a new run directory, reported on stderr. The child
inherits the checkout working directory, `CODEX_ISSUE_RUN` and private
`TEMP`, `TMP` and `TMPDIR` paths. The helper returns the command's exit code.
It never deletes files or changes the parent environment.

- Use this layout for every role and phase, including small probes, scratch
  scripts, SQL databases, test fixtures, temporary source copies, benchmarks,
  review rounds, CI repairs and final checks. Keep comparable runs on the
  same volume. Verify capacity, permissions and actual output paths.
- Check explicit arguments and generated scripts. They can override temporary
  environment variables. For example, in a child script build paths from
  `Path(os.environ["CODEX_ISSUE_RUN"]) / "probe.db"`. For pytest, use the
  private temp defaults or a fresh unused `--basetemp` leaf per invocation.
  Pytest can erase that leaf. Never give it a shared directory.
- For containers, WSL or tools requiring a native launcher, use an equivalent
  fresh subdirectory of the assigned task and verify the guest path with a
  test write. Route scratch output explicitly. Do not redirect source code,
  worktrees, durable reports, shared caches or global settings.
- Record each created directory and any test-only Docker resources in the
  designated report, including failed attempts. Record reused resources as
  protected. Check for accidental writes outside the assigned directory.
  Never create loose folders at a drive or filesystem root.

## Successful completion

After merge and verified Issue closure, wait for writers, tests and children
to finish. Only the manager cleans up. Preserve and verify the commands,
logs, decisions, reproductions, measured comparisons, failure fixtures,
required raw data and acceptance evidence outside scratch. Keep unique or
unverified data. Record exact paths and resource identities before removal.

Reconcile the ledger with the live system. Remove only verified disposable
files and runs owned by this task. Never follow links or junctions, delete
by prefix or age, or sweep the base or shared ancestors. For authorized local
Docker cleanup, preserve required logs and check mounts, active consumers,
database contents and reuse. Remove only confirmed task-exclusive test
containers and then unreferenced disposable test volumes and images. Skip
shared, active, uncertain and recovery resources. Never use global prune.
Recheck retained evidence and record removals, exceptions and failures before
Git cleanup. An incomplete or paused Issue keeps its resources for resumption.
