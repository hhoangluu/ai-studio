# Parallel Work: Worktrees, Ownership, Engine Runs

Read on demand before spawning agents or sessions that change files in parallel.
Extends the Parallel Task Protocol in `.claude/docs/coordination-rules.md`.

## 1. One task, one worktree, one branch

- Every task that changes a game (engine project, code, assets) runs in its own
  `git worktree` of **that game's repository**, on a branch named
  `<agent-or-session>/<task>-<yyyymmdd>` cut from the integration branch.
- Games live in `src/<game>/` as git submodules, each its own repository (see
  `src/CLAUDE.md`). Create game worktrees from the game repository
  (`git -C src/<game> worktree add ../../../<game>-<task> -b <branch>`, a sibling
  of the studio folder), outside the
  studio tree. Studio-level files (`.claude/`, `docs/`, `production/`) are changed
  in a worktree of this studio repository; run `git submodule update --init` in a
  new studio worktree before using its games.
- Commit the project configuration (`CLAUDE.md`, `project.yaml`, ADRs) **before**
  creating worktrees, so every worktree starts with the same rules.
- Unity: create the worktree, then clone `Library/` with `cp -cR` (APFS
  copy-on-write; near-zero disk until the copies diverge). Never symlink or
  hard-link `Library/`. Also copy `UserSettings/Search.index` if present.
- After merge, remove the worktree. An unmerged branch is saved as a bundle
  (`git bundle create <task>.bundle <branch>`) before its worktree is removed.

## 2. One writer per file

No two agents write the same file at the same time. Every brief to a subagent or
session states (template: `.claude/docs/templates/agent-brief.md`):

- the outcome to reach and how it will be checked;
- input files to read;
- **files it may write** (anything else goes in "Requests to owner");
- dependencies on other running tasks;
- the evidence it must return.

A dependency between two running tasks is declared in both briefs. Passing work
between worktrees through `git stash` is a sign a dependency was not declared.

## 3. Engine runs: one runner per worktree

Separate worktrees are separate folders, so their engine editors and batch runs
run in parallel like two developers on two machines. The rule is about **who**
runs the engine inside one worktree:

- Each worktree has exactly one agent that may open the editor, run batchmode,
  builds or engine tests: the agent that owns the worktree. Helpers it spawns
  inside the same worktree do not; they list what they need run under
  "Requests to owner".
- Never two engine processes on the same project folder. Unity locks the folder
  (`Temp/UnityLockfile`); if the editor is open, run batch jobs on an APFS clone
  of the project instead.
- Editor bridges with a fixed port (Unity-MCP `localhost:20917`) serve one editor
  at a time. Before using one, confirm which project the connected editor has
  open. Parallel worktrees use batchmode or a different port.
- Mind the machine: each Unity editor needs several GB of RAM. The number of
  editors the machine can hold is the limit on parallel engine tasks.

## 4. Report format back to the owner

Paths changed · commands run and their result · what the owner must run ·
open assumptions · requests to the owner. No report says "done" without the
command output or capture that shows it.
