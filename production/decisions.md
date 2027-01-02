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

## 2027-01-02 — Fixes found on Poki go into the studio
> "viết cái fix lỗi audio và các lỗi trên poki vào studio và push để các game khác có thể fix ngay từ đầu"

**Why:** Mahjong Zen met these errors only after its release, on Poki's dashboard and in
its reviews. Other games should not repeat them.
**How to apply:** `docs/web-runtime-errors.md` has each fault with its cause, fix and check;
`.claude/engines/web/recipes/` has the code. Build them in from the first build. A new
fault found on a portal is added there.

## 2026-12-25 — This folder is the base for new H5 games
> "clone thư mục này ra để làm các game mới, giữ nguyên các yêu cầu về tính năng, đồ hoạ, feeling, nhưng src rỗng để làm game mới"

**Why:** The next games should meet the same bar as The Last Wall without repeating
every request.
**How to apply:** The requirements, with the user's words, are in
`design/h5-game-requirements.md` and `docs/portal-requirements.md`. Game code, art, names,
numbers and the ruined setting of The Last Wall were left out. The scope of each new game
is still agreed with the user and recorded here before work starts.

## 2026-11-30 — Games attach as submodules; game content is not ignored
> "xoá các phần như asset art project đi để lần sau clone lại project khác nhanh hơn chứ không phai ingore làm các project khác k commit được asset, src thì sẽ có repo riêng nên sẽ gắn 1 repo khác vào"

**Why:** The studio is a clean base to clone for each new project. Ignoring
`assets/` or design docs would stop those projects from committing their own
content; games already have their own repositories.
**How to apply:** The studio ships with no game content. A project attaches its
game with `git submodule add` at `src/<game>/` (`src/CLAUDE.md`). `assets/`,
`design/` and `docs/` are not ignored. The studio is a separate folder
(`~/UnityProjects/ai-studio`); older project folders are never edited to build it.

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
**How to apply:** Superseded in part on 2026-11-30: games attach as submodules,
and game content is not ignored. Commit game work inside the game's repository.

## 2026-11-29 — Parallel engine runs
> "2 worktree thì sẽ không liên quan gì nhau như 2 developer muốn test song song"

**Why:** Worktrees are separate folders; engines lock per folder, not per machine.
**How to apply:** One engine runner per worktree, never "one engine for the
whole studio" (`.claude/docs/parallel-work.md` §3).

## 2027-01-02 — Poki: no layouts for browser bars or Poki's button
> "ko cần lo trình duyệt che poki sẽ đặt trong ifame rồi" / "ko cần lo chuyện đó luôn"
> "note lại trong doc cho studio rồi pushh lên cho các game khác biết là ko cần"

**Why:** Poki shows the game in its own iframe, so this work is wasted.
**How to apply:** `docs/portal-requirements.md`, "Screens and languages".

## 2027-01-02 — The studio's push lock is against mistakes only
> "sửa thành khi tôi yêu cầu push studio thì push, dòng đó là để không ai push nhầm studio thay vì src"

**How to apply:** `src/CLAUDE.md`, "Studio Layout". Asked to push the studio: push. Not asked: never.
