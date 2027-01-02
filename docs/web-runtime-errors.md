# Web runtime errors: fix these from the first build

Faults that reached real players of Mahjong Zen on Poki and were fixed there on
2026-12-27 (Phaser 3.90.0). They need a phone call, a collapsing frame or an odd GPU to
appear, so testing at the desk misses them. Build the fixes in from the start instead of
waiting for the portal's error dashboard.

**When:** before the first portal build of any web game, and when a portal reports
an error. Ready-made code is in `.claude/engines/web/recipes/`: copy the file to the
path in the table, and its test to `tests/unit/` without the `.tmpl`.

| Recipe | Copy to | For |
|---|---|---|
| `audioResumeGuard.ts` | `src/audio/` | every game whose sound runs through Phaser, or that calls `resume()` in its loop |
| `musicLibrary.ts` | `src/audio/` | every game with music tracks |
| `wrapWidth.ts` | `src/ui/` | every Phaser game with wrapped text |

## By error message

On Poki's dashboard unless marked *own testing*.

| Message | Cause | Fix |
|---|---|---|
| `Cannot resume an interrupted AudioContext` (Chrome), `Failed to start the audio device` (Safari) | §1 | `installAudioResumeGuard()` |
| `wordWrapWidth < a single character` | §3 | `safeWrapWidth()` |
| `Uniforms with the same name but different type/precision`, the game never starts | §4 | drop Light2D |
| A resize handler touches destroyed objects | §5 | release on the root's `destroy` |
| `Unable to decode audio data` (*own testing*) | §2 | `MusicLibrary` skips the track |
| `Framebuffer status: Incomplete Attachment`, blank canvas (*own testing*) | §6 | wait for a size |

### 1. The browser refuses to restart sound

A call, another app's audio or the lock screen leaves the AudioContext `interrupted` or
`suspended`, and `resume()` rejects until it is over. Phaser asks on every frame and
ignores the answer, so one phone call fills the dashboard. Worse, a refusal during the
first-touch unlock leaves the game **silent for the whole session**. Phaser 4.2.1 has the
same code.

- Phaser sound: `installAudioResumeGuard(game.sound.context)` right after
  `new Phaser.Game(...)`. The full snippet is at the top of the recipe.
- Own Web Audio: ask on a gesture, whenever the state is not `running` (testing for
  `suspended` misses `interrupted`), and always catch:
  `if (ac.state !== 'running') ac.resume().catch(() => {});`. The studio's scaffold and
  starters do this.
- Never silence every rejection with a global `unhandledrejection` handler: it hides the
  real faults too.

### 2. Music that never arrives

Not an error message, but the same players heard it. Music queued on a scene's loader is
cancelled when that scene shuts down, so changing level early meant no music all session.

- Fetch music outside any scene, one track at a time: `MusicLibrary`. Ask for the next
  track about 30 s before the current one ends.
- Release a track after it has played. A file under 1 MB is about 35 MB once decoded;
  three tracks held 94 MB.
- A failed download may be tried again. A track that cannot be **decoded** is skipped for
  good: fetching it again costs the player the same megabyte for the same failure.
- Short effects may stay on the boot loader. Music never holds up the loading bar.

### 3. Word wrap in a collapsed frame

A portal frame can be a few pixels wide for a moment, while it opens or the phone turns.
Phaser's advanced wrap **throws** when one letter does not fit, and the screen stays
half-built. Phaser 4.2.1 still does.

Pass every advanced wrap width through `safeWrapWidth(width, fontSize)`:
`wordWrap: { width: safeWrapWidth(w, size), useAdvancedWrap: true }` and
`setWordWrapWidth(safeWrapWidth(w, size), true)`. Test each screen in a frame 5 px wide.

### 4. Light2D stops the boot (Phaser 3 only)

Phaser 3 compiles every stock pipeline at boot, used or not. Light2D declares
`uResolution` in both shaders with different precision; some GPUs refuse to link it, and
the player gets no game. Unless the game uses Light2D, drop it in the **same task** as
`new Phaser.Game(...)`, before the pipelines are built:

```ts
if (game.renderer instanceof Phaser.Renderer.WebGL.WebGLRenderer) {
  game.renderer.pipelines.classes.delete(Phaser.Renderer.WebGL.Pipelines.LIGHT_PIPELINE);
}
```

Phaser 4 has no pipelines, so this does not apply there.

### 5. Listeners that outlive their scene

`scene.scale`, `game.events` and `window` belong to the game, not the scene. A scene
shutdown destroys your objects **without** calling your own `destroy()`, and the next
resize then lays out shapes that are gone. Tie the release to the object itself:

```ts
scene.scale.on('resize', this.layout, this);
this.root.once('destroy', () => scene.scale.off('resize', this.layout, this));
```

### 6. Starting inside a hidden frame

A portal frame that loads hidden has no
size. WebGL created at 0x0 stays blank, and a later resize does not repair it. Create the
game only once its parent measures at least 1x1 (`ResizeObserver`), with a timeout that
forces a size.

## What Poki's review sent back

Reviews of 2026-10-28 and 2026-10-30. The ad rules are in `docs/portal-requirements.md`;
these are the ones that were missed.

- `commercialBreak()` ran on **every** return to the board. It belongs only on the way
  into a new level, and on leaving a pause or settings menu into play. Closing another
  popup, the end of a rewarded ad or coming back to the tab only calls `gameplayStart()`.
- An ad ran between two menus, because a popup opened over the new level. Remember that a
  break is due, and spend it when play really starts.
- A commercial break ran straight after a rewarded one. Same fix.
- Reward buttons: never green, a video icon on each, and the plain button above it at the
  same size.
- "No ad available" and "Ad skipped" messages had to go.

## Before a portal build

- [ ] Each recipe that applies is in and its test passes.
- [ ] Phaser 3: Light2D is dropped, or the game uses it.
- [ ] On a real phone: take a call or play another app's audio in the middle of a level,
      come back, tap once. Sound returns and the console shows no error.
- [ ] Change level before the music has loaded (slow connection in the browser's tools).
      It still starts.
- [ ] Shrink the frame to 5 px wide on every screen, then back. Nothing throws, and the
      screen is whole.
- [ ] Resize after every scene change. No error.

After release, read the portal's error dashboard. Add any new fault here, with its
message, cause and fix.
