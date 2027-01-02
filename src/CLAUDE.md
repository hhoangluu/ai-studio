# Source Directory

When writing or editing game code in this directory, follow these standards.

## Studio Layout: games are git submodules

Each game lives in `src/<game>/` as **its own git repository**, attached to the
studio as a git submodule. The studio records which commit of the game it uses;
the game's code, assets and history stay in the game's repository.

| Task | Command (from the studio root) |
|---|---|
| Attach a game | `git submodule add -b main <game-repo-url> src/<game>` then commit `.gitmodules` + `src/<game>` |
| Clone studio with games | `git clone --recurse-submodules <studio-url>` |
| Games missing after a plain clone | `git submodule update --init --recursive` |
| Work on the game | `cd src/<game>` and use git there as in any repo: branch, commit, push go to the **game's** remote |
| Record the game's new commit in the studio | `git add src/<game>` then commit in the studio |
| Pull the latest game commit | `git submodule update --remote src/<game>` |
| Detach a game | `git submodule deinit -f src/<game>` then `git rm src/<game>` |

Rules:

- Commit inside `src/<game>/` first, then the pointer in the studio. A studio
  commit that points at a game commit nobody pushed cannot be cloned elsewhere.
- A submodule checkout starts on a detached HEAD: `git switch <branch>` inside
  `src/<game>` before committing there.
- Games that store art/audio with Git LFS need `git lfs install` on the machine
  before cloning, or the files arrive as pointer stubs.
- Pushing the game and pushing the studio are both `push_deploy` (always ask).
- **When the user asks to push the studio, push it.** In a game's folder the `studio` remote
  has a dead push address (`DISABLED_studio_is_read_only_from_here`). It is there only so
  that nobody pushes the studio by mistake instead of the game in `src/`; it does not
  overrule the user. Push with the real address for that one time and leave the lock in
  place: `git push "$(git remote get-url studio)" <branch>:main`. Only studio files go up,
  from a branch cut from `studio/main`, never the game's branch.
- Game-specific rules (engine version, render pipeline, platform) belong in the
  game's own `CLAUDE.md`/`AGENTS.md`, not here. Set `engine.code_root` in
  `project.yaml` to the game's code folder (e.g. `src/<game>/Assets` for Unity).

## Engine Version Warning

The LLM's training data predates the pinned engine version.
**Always check `docs/engine-reference/` before using any engine API.**
Do not guess at post-cutoff API signatures — look them up first.

## Coding Standards

- All public APIs require doc comments
- Gameplay values must be **data-driven** (external config files), never hardcoded
- Prefer dependency injection over singletons for testability
- Architecture decisions go in `docs/architecture/` as ADRs — **how many depends on
  `modes.workflow`**: all at `full`, critical only at `standard`, none required at
  `minimal` (the decision log carries them)
- Commits must reference the relevant story ID or design document

## File Routing

Match the engine-specialist agent to the file type being written.
`/setup-engine` records which specialist handles code, shaders and UI in the
`specialists` block of `project.yaml`.

When in doubt, use `specialists.code` from `project.yaml`.

## Tests

Tests live in `tests/` — not in `src/`.
Run `/test-setup` to scaffold the test framework if it doesn't exist yet.
Every gameplay system should have unit tests covering its formulas and edge cases.

## Verification-Driven Development

Write tests first when adding gameplay systems.
For UI changes, verify with screenshots.
Compare expected output to actual output before marking work complete.
