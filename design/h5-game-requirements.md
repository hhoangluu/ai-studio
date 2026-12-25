# H5 game requirements

What every new game in this studio must have. The user set these while making
The Last Wall; on 2026-12-25 they asked for the same features, graphics and feel
in the next games, starting from an empty `src/`.

- **Quoted lines are the user's own words** and are decided.
- **"Start from" values** worked in The Last Wall. The user has not signed them off
  one by one, so tune them for the new game.
- **"If the game has…"** rules apply only when the new game has that element.
- Names, world, characters, story, levels, numbers, art and music of The Last Wall
  do **not** carry over. Each game gets its own.

A game may differ from a rule here only when the user says so. Write the exception
in that game's `docs/GDD.md`.

## 1. Product

> "hãy đảm bảo có bản chơi được bằng phaser [...] để submit crazygame + poki (viết 1 sdk adapter để swich qua lại dễ dàng) đảm bảo là feeling + đồ hoạ phải tốt nhất nha, optimize init download size <15mb dùng cách tương tự addressables, hãy giao các agent theo flow. Ghi lại tất cả yêu cầu không được dừng lại cho đến khi có bản hoàn hảo, cần test thêm gì thì cứ mở game đang kết nối trên đth"

1. A complete, playable browser game: Phaser, TypeScript, Vite. Not a demo of one mechanic.
2. Ready to submit to **CrazyGames and Poki**. One SDK adapter, portal chosen by build flag.
3. Initial download **under 15 MB**. Packs load on demand, Addressables style.
4. Work is split between agents following the studio flow, one writer per file.
5. Keep going until the build is good. Test on the connected phone, not only on the PC.
6. Original work: own name, world, characters, art, levels, numbers and music. No code,
   data or assets from anyone else's game.

## 2. Graphics

> "nhớ làm hiệu ứng và môi trường cho xịn vào nhé, không được qua loa đâu, phần nhìn phải đỉnh chóp cho tôi"

- Effects and environments are a first-class goal, planned from the first milestone, not
  polish at the end.
- Scenery is layered and **moves**: sky, far, middle and near layers, with things that fly,
  sway, drift or glow. Every region or chapter has its own look, not a recolour.
- Effects are rich but readable: the player always sees what hit what. Characters stand out
  from the background in every scene.
- **The setting follows the game's name and story.** The user's note for The Last Wall was
  "the last wall nên bối cảnh phải hoang tàn chút vì đây là thành trì cuối cùng". The ruined
  look belongs to that game; the rule to keep is that the mood is chosen on purpose and
  every scene serves it. Art direction of a new game is the user's call: propose, then ask.
- Export art at 2x. Judge it on captures at real screen sizes, and check it runs smoothly
  on the phone.

## 3. Feel

> "các feeling về camera shake, health hit acc cũng phải thật chỉnh chu nha, đỉnh nóc cho tôi"
> "gia tốc tụt máu khi dính damage của thanh máu á"

**Camera**
- Shake has strength tiers by size of event. Smooth noise, never flicker. Many small hits
  must not add up to a big shake.
- Big events also push the camera in a direction (it springs back past centre once), punch
  the zoom, stop the action for a moment, and may slow time for the biggest one.
- Start from, on a 0–1 scale: tiny hit 0.14, medium 0.2–0.3, heavy 0.4–0.55, boss arrives
  0.75, losing 0.85, boss dies 1. Boss death: 0.18 s stop, then time at 0.35 for 1.1 s.

**Health bars** ("health hit acc" is the acceleration of the drop, not accuracy)
- The real value drops at once. A trailing strip holds a beat, then falls **faster and
  faster** until it lands.
- Repeated hits add up in the strip. Heavier hits fall harder, with a jolt and a flash.
- The same for the player, the base and bosses.
- Start from: hold 0.26 s, acceleration 1.5 bar/s² × (1 + 5 × the share lost), flash
  fading in 0.2 s. Fresh hits may hold the strip again, up to 2.2 × the hold in total.

Feel maths lives in its own file with no Phaser or DOM, so it can be unit tested.

## 4. Sound

> "SFX chưa đã lắm" / "lúc win chưa có âm thanh"

- Punchy sound from the first playable. Every player action, hit, reward and state change
  is heard.
- **Winning has its own tune** that stands out, longer for a bigger win. Losing has one too.
- Three groups: big hits, constant small sounds, UI. Big hits push the music and small
  sounds down for a moment.
- Many small events at once are heard as a rising roll, not as noise. Left and right follow
  the place on screen.

## 5. Interface

> "để UI phù hợp hơn trên web PC hãy làm thêm phiên bản UI cho PC và mobile"

Two separate layouts, not one that stretches:
- **PC, landscape:** side panel, hover details, hotkeys. Works from 640x360 to 1920x1080.
- **Mobile, portrait:** play area on top, controls in thumb reach, thumb-sized buttons.
- Touch in landscape uses the PC layout with larger targets.

> "tìm cách tối ưu UI trên mobile, thanh máu boss đang che mất character, bên ô nhiệm vụ reset lửa cũng đang đè lên khung tab"

- Nothing may cover the characters, the play area or the tabs on a phone.

> "làm sao để xem được thông tin từng character"

- If the game has characters, units or items: details open on hover (PC) or by tapping the
  portrait (mobile). Opening them never buys anything or pauses the game.

> "phần kĩ năng chưa hiện rõ trạng thái cái nào bật cái nào tắt"
> "UI kỹ năng khi không đủ tiền thì chỉ cần làm tối + hiện tiền price thôi không cần làm 30/120 đâu"

- If something can be on or off, its state is clear at a glance.
- Anything the player cannot afford: dimmed button with **the price only**, never "30/120".

> "UI sửa lại cho máu của lửa vào trên đầu lửa, nhỏ thôi vì có số hiển thị rồi, máu boss vẫn nằm giữa, wave progress thì ẩn lúc đang có boss cũng được"
> "để máu lửa bên cạnh bom nắng đi"
> "cho thanh máu boss ngắn lại chút đang dài quá r"

- If the game has bosses: health centred at the top, about 60% of the width on phones and
  clearly shorter than the play area on PC. Stage progress hides while a boss is there.
- If the player defends or carries a main health: a small plate with the number and a thin
  bar, beside the main controls, not over the action.

## 6. Languages

> "nhớ làm cả đa ngôn ngữ tự động detect các kiểu nhé"

- Picked automatically, first match wins: the player's own choice, `?lang=` in the address,
  the portal's locale (CrazyGames `systemInfo.locale`), the browser's list, English.
- A language button on the title and pause screens.
- No text in the code. Fonts must cover every letter of every language shipped; load only
  the player's own.
- Start from 18: en es pt fr de it nl pl tr ru uk vi id th ja ko zh zh-TW.

## 7. Portals, ads and store material

Rules, limits and adapter behaviour: `docs/portal-requirements.md`.

> "tham khảo họ làm như nào rồi báo cho tôi để tối ưu monetize"

- Monetisation: research public pages, report with a proposal, and let the user pick
  before changing ad placement.

> "làm thumb poki và crazygame" / "cả video để submit crazygame ữa"

- Every game ships store pictures for both portals and the CrazyGames preview films, made
  from its own art and real play. Uploading is always asked.

## 8. Done means

- [ ] Played from start to end, on PC and on the connected phone.
- [ ] Looked at in 360x649, 390x844, 836x470 and 1280x720, in English and one long language
      (de or ru). Captures kept.
- [ ] Taps land where the finger is, tested with real touch at screen densities 1, 2 and 3.
      (In The Last Wall bombs missed on sharp screens because positions were halved.)
- [ ] Rules run without Phaser or DOM, with a seed, and are unit tested. Numbers live in a
      data file.
- [ ] A bot can play the campaign, so difficulty is measured and not guessed.
- [ ] Both portal builds pass the size and content audit.
- [ ] Values chosen for the user are listed in `production/unconfirmed-adaptations.md`.
