---
name: vfx
description: "Make or fix a Unity particle VFX the way a VFX artist works: brief -> textures -> JSON recipe -> build -> capture -> independent review by vfx-reviewer -> one fix per round -> verify. Unity 6 + URP 17 via the com.aivfx package. Use for any request to create, tune or review a game effect (hit, explosion, heal, pickup, aura...)."
argument-hint: "<unity-project> <EffectID> [\"what the effect should be\"] | install <unity-project>"
user-invocable: true
allowed-tools: Read, Glob, Grep, Write, Edit, Bash, Agent, AskUserQuestion
model: inherit
---

# VFX (AIVFX)

`S` = this skill folder (`.claude/skills/vfx`). `P` = the Unity project (usually
`src/<game>`). Commands: `python3 S/scripts/vfx.py <cmd> P ...`.
References: `S/references/recipe-schema.md` (recipe fields and conventions),
`S/references/rubric.json` (how effects are judged), `S/references/brief-template.json`.

Studio policy applies (`.claude/docs/studio-autonomy-policy.md`). In this skill:
- **external_calls**: every `gen_image.py` API call. Ask the user first, stating
  provider, model and count; only then pass `--yes`.
- **design_values**: a brief with `replaces_existing: true` (changing an effect the
  game already has), a palette or art direction the user has not given, or a budget
  over 150 particles. Ask, or record in `production/unconfirmed-adaptations.md`.
- Never read `~/.config/aivfx/.env` or print an API key.

## 0. Setup (once per game)

1. `vfx.py install P` embeds `packages/com.aivfx` in `P/Packages/` and creates
   `Assets/AIVFX/{Recipes,Briefs,Textures}`. Requires Unity 6 + URP 17. If the game
   uses Built-in RP or HDRP, stop and report `NOT SUPPORTED: render pipeline` — do not
   install.
2. Add `AIVFX_Clips/` and `AIVFX_Work/handoff/` to the game's `.gitignore`. Keep
   `AIVFX_Work/reviews/` tracked: it is the review record.

## 1. Brief before recipe

`vfx.py brief-new P <ID>`, then fill `Assets/AIVFX/Briefs/<ID>.brief.json`:
category, element, 3 keyframes (time + what is on screen), palette roles (core,
body, rim, smoke), beats (anticipation, impact, body, dissipation), the layer plan
(role, texture, blend), budget, **acceptance** (checkable statements), **avoid**.
`vfx.py brief-validate P <ID>` must print `BRIEF OK` before any recipe work.

Every effect needs a time structure (anticipation → impact → body → dissipation)
and value layering (hot core, saturated body, darker rim/smoke). The body must
change shape, not only scale and fade.

## 2. Textures

- Use package textures first (`recipe-schema.md` table).
- Math shapes (glow, ring, streak, noise, spiral): add a block to
  `packages/com.aivfx/Tools/gen_textures.py` with a fixed seed, write the PNG to
  `P/Assets/AIVFX/Textures/`.
- Painted shapes (flame tongue, slash, crack, ice shard, rune, smoke wisp): Claude
  cannot draw them and must not fake them in code.
  `python3 S/scripts/gen_image.py --project P --name T_X --prompt "..."`:
  - no key configured → it prints the prompt; give it to the user and wait for an
    image, then `--from-file <path>`;
  - key configured → `--dry-run` first, ask the user (external_calls), then `--yes`.
  - First-time key setup: the **user** runs `gen_image.py --setup` and pastes the key
    into `~/.config/aivfx/.env` themselves.
  Every generated texture gets a receipt in `Assets/AIVFX/Textures/texture_prompts.json`.

## 3. Recipe

Write `Assets/AIVFX/Recipes/NN_<ID>.json` from the brief (`recipe-schema.md`).
One layer per planned role; alpha layers before additive ones; total `maxParticles`
within the brief budget.

## 4. Build and look

`vfx.py build P --ids <ID>`. If the Editor has the project open it builds an APFS
clone and copies the captures back (then the user presses AIVFX > Build All for the
prefabs). Exit 0 = built, 1 = errors (read the log it names), 2 = nothing captured.

Open `AIVFX_Filmstrips/<ID>.png` and a few `AIVFX_Clips/<ID>/f_*.png` yourself and
fix anything obviously broken (empty, off-frame, wrong colour) before asking for review.

## 5. Independent review

1. `vfx.py handoff P <ID>` → `AIVFX_Work/handoff/<evidence>/REVIEW.md`. Exit 2 means
   the captures are empty: fix the build, do not send it for review.
2. Spawn the `vfx-reviewer` agent with **only**: "Review the effect described in
   `<path to REVIEW.md>`. Follow it exactly." Do not add the recipe, the brief, your
   intentions or what you changed. The author never scores its own work.
3. `vfx.py review-submit P <report.json> --reviewer vfx-reviewer`. It rejects stale
   evidence, inconsistent verdicts and reports that read files outside the evidence.

## 6. Iterate: one fix per round

Apply only the reviewer's `fix` (one class of problem), rebuild, new handoff, new
review. Stop after 5 rounds without `ship` and report the open items with the last
review's scores.

## 7. Done means verified

`vfx.py verify P <ID>` → `verified: true` needs a valid brief, the current evidence
reviewed with `ship`, and the particle budget met. Report done only with that output.
`NOT ASSESSED` (exit 2) is not a pass: say what is missing. Offer a clip
(`AIVFX_Clips/<ID>/` frames → mp4 with ffmpeg) for the user to watch.
