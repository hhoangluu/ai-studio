# Example: procedural VFX textures (AIVFX)

`gen_textures.py` draws every particle texture of the AIVFX pipeline from math
(radial falloff, exponential streaks, fBm noise, looping sine noise). No image
model, no third-party assets, so there is no license or `external_calls`
question.

Source project: `~/UnityProjects/AIVFXLab` (Unity 6000.3, URP 17.3), where the
script lives at `Tools/gen_textures.py`.

**Verified 2026-11-30:** running it into an empty folder reproduces all 11
textures in `AIVFXLab/Assets/AIVFX/Textures` pixel-for-pixel (SHA-256 of the
script: `e46a81e2…96b4`).

## Run

```bash
pip3 install numpy pillow
python3 gen_textures.py <output-folder>   # default: ../Textures (the package defaults)
```

A game's own textures go to `<game>/Assets/AIVFX/Textures/`; a texture there with
the same name overrides the package default.

Write to a scratch folder first and compare before overwriting a game's textures.

## What it makes

| Texture | Size | Method | Blend |
|---|---|---|---|
| T_Glow, T_Dot | 128 | radial falloff | additive |
| T_Star | 128 | two crossed exponential streaks + core | additive |
| T_Ring | 128 | gaussian ring at r≈0.78 | additive |
| T_Streak | 128 | vertical streak (for stretched billboards) | additive |
| T_Smoke | 128 | fBm noise × soft disc, blurred | alpha |
| T_Swirl | 128 | ring × spiral sine | additive |
| T_Heart | 128 | implicit heart curve | alpha/additive |
| T_Confetti_2x2 | 128 | rect, circle, triangle, squiggle sheet | alpha |
| T_Flame_4x4 | 512 | looping noise-swayed teardrop, white core in RGB | additive, tinted |
| T_Explosion_8x8 | 1024 | 16 expanding blobs, heat ramp white→orange→smoke | alpha, color white |

Textures are white in RGB with the shape in alpha (except the explosion sheet),
so the particle `color` tints them.

## Adding a texture

Add a new block in section 1 (single sprites) or 2 (flipbooks), call
`save_mask("T_Name", alpha)`, keep the seed fixed so the output is reproducible,
and document it in the game's `AGENTS.md` texture table.

Part of the `com.aivfx` package and the studio `vfx` skill
(`.claude/skills/vfx/SKILL.md`). Painted shapes that math cannot draw go through
`.claude/skills/vfx/scripts/gen_image.py` instead.
