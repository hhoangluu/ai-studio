# Studio Decisions

Dated user decisions and corrections that change how the studio works.
Newest first. Agents append here instead of keeping these only in memory
(`.claude/docs/context-management.md`, "The repo is the source of truth").

Entry format:

```markdown
## YYYY-MM-DD — [short title]
> "[the user's own words]"

**Why:** [the reason the user gave, or the incident behind it]
**How to apply:** [what agents do differently from now on, and where]
```

---

## 2026-11-29 — Studio becomes its own repository
> "bản này sẽ ko liên quan repo cũ nữa"

**Why:** The studio is the base for a fully agent-run game studio and evolves on
its own, no longer tracking the upstream template.
**How to apply:** No upstream remote. Changes to the framework are made and
reviewed here. The MIT notice of the original template stays in `LICENSE`.

## 2026-11-29 — Games are separate repositories
> "Chỉ framework"

**Why:** Game projects are large (Unity `Library/`, art, audio) and already have
their own repositories.
**How to apply:** `src/<game>/`, `assets/` content and game GDDs stay out of this
repository (`.gitignore`). Commit game work inside the game's own repository.

## 2026-11-29 — Parallel engine runs
> "2 worktree thì sẽ không liên quan gì nhau như 2 developer muốn test song song"

**Why:** Worktrees are separate folders; engines lock per folder, not per machine.
**How to apply:** One engine runner per worktree, never "one engine for the
whole studio" (`.claude/docs/parallel-work.md` §3).
