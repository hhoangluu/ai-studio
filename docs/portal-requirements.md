# Portal requirements: Poki and CrazyGames

Rules for every game's builds, ads and store material. Collected for The Last Wall on
2026-12-24 and 2026-12-25 from the pages under Sources. **Portals change their rules: check
the sources again before each submission.**

## Builds

- One codebase, `vite --mode web|poki|crazygames`. The build contains only the chosen
  portal's driver and SDK script.
- Relative paths only. No source maps, no external URLs other than the portal's SDK, no
  other portal's code.
- A release script builds, audits and zips each portal. A build that fails its audit gets
  no zip.
- Sizes: initial download warns at 8 MB and fails at 15 MB; total under 250 MB and 1500
  files (CrazyGames limits). Under 20 MB initial is needed for CrazyGames' mobile homepage,
  measured up to the first `gameplayStart`.
- Pack budgets to start from: boot 150 KB, core 3 MB, one region or chapter 700 KB, one
  music track 900 KB. The Last Wall starts after about 3.5 MB.

## SDK adapter

One `Platform` interface, one driver per portal. The game says what it wants; the shared
core decides what the portal hears.

- `init()` never rejects and never takes over 4 s. A late SDK is still connected.
- Loading and gameplay events never repeat. `gameplayStart` waits for the first tap or key.
- Nothing is sent while an ad is open. `gameplayStop` goes before an ad, `gameplayStart`
  after it, unless the game has stopped.
- `onStart` fires only when an ad is on screen; `onEnd` follows exactly once.
- An SDK that does not answer frees the game after 10 s. An ad that never ends is closed
  after 180 s.
- The game mutes in `onStart`, blocks input from request to resolve, and is silent whenever
  the portal says so.
- Reward availability is read each time a reward button is shown.
- Saves: CrazyGames data module when it works, then localStorage, then memory. A late SDK
  must never overwrite good cloud progress.

## Ads

- Commercial breaks only on the way **into** gameplay: a new round, or leaving a pause or
  settings menu (Poki's review asked for that one). Never between two menus, nor right
  after a rewarded ad.
- Rewarded ads only by the player's choice. The normal button beside them has the same or
  larger size, and the same font and colour (CrazyGames). On Poki the reward button has a
  video icon and is never green.
- No message of our own about ad blockers or missing ads (Poki).
- CrazyGames Basic Launch has no ads: hide reward buttons, do not leave them dead.
- No purchases, outside links or fullscreen button.
- Poki advises against a second currency when nothing is sold for money.
- `happytime()` for bosses and records only.

## Screens and languages

- Fill 640x360, 836x470 and 1031x580, and work on phones and tablets.
- **Not needed for Poki** (user's decision, 2027-01-02): layouts for a phone screen shortened
  by the browser's own bars (such as 705x224 on a Samsung S22 held flat), and moving the
  layout out of the way of Poki's own button at the left edge. Poki puts the game in its
  own iframe. Do not spend agents or tests on either.
- English is mandatory. CrazyGames wants listed languages to read well: have a native
  speaker look before listing one.

## Store material

| File | Rule |
|---|---|
| Poki thumbnail 1:1 | at least 628x628 (make 1024x1024), full bleed, no text, no border, away from #83FFE7 |
| Poki animated thumbnail | before global release: 1:1, 1080x1080 or more, 4–6 s, 50 fps or more, mp4, no sound |
| CrazyGames covers | 1920x1080, 800x1200, 800x800: same picture idea, title only, no border, badge or "play" text |
| CrazyGames films | 1920x1080 and 1080x1620 (our reading of "1080p, 2:3"), 15–20 s, under 50 MB, no sound, no cursor, opens on the cover, no black frames |

## Before submitting

- Go through the checklist in `docs/web-runtime-errors.md`: errors real players hit on Poki.
- Poki: run the zip through the Poki Inspector and read the event log.
- CrazyGames: test on the Preview tool (on localhost the data module always works and ads
  are placeholders). Select Progress Save, or every data call throws.
- Uploading or submitting is `push_deploy`: always ask the user.

## Sources

- Poki: `@poki/sdk` 0.0.5 on npm; developers.poki.com/guide/sdk-html5, /sdk-overview,
  /requirements-quality, /external-resources-policy, /game-thumbnail, /your-game-page
- CrazyGames: sdk.crazygames.com/crazygames-sdk-v3.d.ts; docs.crazygames.com/sdk/video-ads,
  /sdk/game, /sdk/data, /sdk/intro, /requirements/technical, /requirements/ads,
  /requirements/game-covers
