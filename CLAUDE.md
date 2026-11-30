# Project notes

## Design: Frutiger Aero for everything
Every new screen, app, panel, button and icon follows the Frutiger Aero template in `docs/design/frutiger-aero.png`:
- 2000s tech optimism: glossy gradients with a white highlight on the top half and a soft shadow below; rounded shapes.
- Signature colours: deep aqua blue `#0288d1`, green `#34c759`, sky blue `#5ab8ff`, pale aqua `#aee6fb`, white. Blue for normal actions, green for the main/positive action, red only for warnings or things that need attention.
- Frosted-glass panels (translucent white, white 1px border, blur), bubble effects, glass reflections, nature imagery, soft shadows.
- Prefer icons and visuals over explanatory text: show state with glossy icons (check, cross, heart, arrows), not sentences.
- Phone (TouchAble) apps: a glossy rounded-square icon with a top highlight (`.iicon`), early-iPhone navigation bar, grouped white rows.
Existing styles to reuse: `.btn` / `.btn.gold` / `.btn.red`, `.gtalk` panels, `.gsit` round action buttons, `.igroup` / `.irow` / `.imcard` / `.imbtn` in phone apps.

## Gotcha
`web/template.html` has no doctype, so it renders in quirks mode where id and class selectors are case-insensitive: never give two elements ids that differ only in case (e.g. `gTalk` and `gtalk`).

## Build
Edit `web/template.html`, then `python3 tools/build_web.py` (never edit `web/character-creator.html` by hand). Game data comes from `tools/make_game.py`, `tools/make_social.py`, `tools/make_visitors.py`.
