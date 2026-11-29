#!/bin/bash
# Claude Code PreToolUse hook (Bash): ask before a commit or merge lands on the
# integration branch. Studio categories `merge_to_main` (and commits on main) in
# .claude/docs/studio-autonomy-policy.md. Task branches pass silently.
#
# Output: hook JSON with permissionDecision "ask" (the user approves or denies in
# the normal permission prompt). Never blocks outright; any parse failure on a
# command that mentions commit/merge also asks, so a check that cannot run does
# not pass in silence.
#
# Protected branches: main, master, and any name listed (space separated) in
# CCGS_PROTECTED_BRANCHES.

INPUT=$(cat)
case "$INPUT" in
  *'"tool_input"'*[Cc][Oo][Mm][Mm][Ii][Tt]*|*'"tool_input"'*[Mm][Ee][Rr][Gg][Ee]*) ;;
  *) exit 0 ;;
esac

PY=$(command -v python3 || command -v python || true)
if [ -z "$PY" ]; then
  printf '%s\n' '{"hookSpecificOutput":{"hookEventName":"PreToolUse","permissionDecision":"ask","permissionDecisionReason":"guard-main-branch: no Python found, cannot tell which branch this commit/merge targets."}}'
  exit 0
fi

printf '%s' "$INPUT" | CCGS_PROTECTED_BRANCHES="${CCGS_PROTECTED_BRANCHES:-}" "$PY" -c '
import json, os, re, shlex, subprocess, sys

def ask(reason):
    print(json.dumps({"hookSpecificOutput": {
        "hookEventName": "PreToolUse",
        "permissionDecision": "ask",
        "permissionDecisionReason": reason}}))
    sys.exit(0)

try:
    data = json.load(sys.stdin)
    cmd = data.get("tool_input", {}).get("command", "") or ""
    cwd = data.get("cwd") or os.getcwd()
except Exception:
    ask("guard-main-branch: could not read the command; confirm the target branch.")

protected = {"main", "master"} | set(os.environ.get("CCGS_PROTECTED_BRANCHES", "").split())

def branch_of(path):
    try:
        out = subprocess.run(["git", "-C", path, "branch", "--show-current"],
                             capture_output=True, text=True, timeout=5)
        return out.stdout.strip() if out.returncode == 0 else None
    except Exception:
        return None

here = cwd
for seg in re.split(r"&&|\|\||;|\n", cmd):
    seg = seg.strip()
    if not seg:
        continue
    try:
        words = shlex.split(seg)
    except ValueError:
        words = seg.split()
    if not words:
        continue
    if words[0] == "cd" and len(words) > 1:
        target = os.path.expanduser(words[1])
        here = target if os.path.isabs(target) else os.path.normpath(os.path.join(here, target))
        continue
    if words[0] != "git":
        continue
    repo, i = here, 1
    while i < len(words) and words[i].startswith("-"):
        if words[i] == "-C" and i + 1 < len(words):
            t = os.path.expanduser(words[i + 1])
            repo = t if os.path.isabs(t) else os.path.normpath(os.path.join(repo, t))
            i += 2
        elif words[i] in ("-c", "--git-dir", "--work-tree") and i + 1 < len(words):
            i += 2
        else:
            i += 1
    if i >= len(words):
        continue
    sub = words[i]
    rest = words[i + 1:]
    if sub == "merge" and any(a in ("--abort", "--quit") for a in rest):
        continue
    if sub not in ("commit", "merge"):
        continue
    br = branch_of(repo)
    if br is None:
        ask(f"guard-main-branch: git {sub} in {repo}, but its branch could not be read. Confirm before it lands.")
    if br in protected:
        ask(f"Studio policy (merge_to_main): git {sub} would land on protected branch \"{br}\" in {repo}. "
            "Agents commit on task branches; only the user approves commits/merges on the integration branch.")
sys.exit(0)
'
exit 0
