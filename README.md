# Lifetime 🌱

A text-based life simulator inspired by the classic "life sim" genre. Live a whole life one year at a time, from birth to death, and see where your choices take you.

**Play:** open `index.html` in any modern browser. There's no build step and no dependencies. Your progress saves automatically to `localStorage`.

## Features
- **Character creator:** pick name, gender, country, skin tone, hair color and style, eye color, build, height, glasses, freckles and beard, or randomize them. Every character in the game (parents, siblings, partners, friends, inmates) gets a random appearance and personality trait, drawn as an SVG avatar that ages with them. Children inherit their parents' looks. A salon lets you restyle or dye your hair later.
- **26 countries,** each with local names, regional appearance, and its own school system:
  - school stages with local names (Grundschule → Gymnasium, Primaria → Secundaria → Preparatoria, Primary → Secondary → Sixth Form, …)
  - national exams graded in the country's real format: SAT, GCSEs/A-Levels, Abitur, Baccalauréat, Gaokao, Suneung, Leaving Cert, ATAR, NCEA, WAEC, Matric, ENEM and more
  - real universities from elite to easy-entry, with admission odds based on your exam results, and local tuition costs
  - country-specific school life: uniforms, cram schools (juku, hagwon), prom and matric dance, quinceañera, Carnaval, Korean military service, Japanese cleaning duty, French strikes, schoolies, Transition Year, studenten and more
- **Age up:** a big green button advances one year. There are 100+ random events with choices, from toddler to retiree.
- **Stats:** Happiness, Health, Smarts and Looks, plus hidden karma.
- **Careers:** 20 career tracks, interviews, part-time work, promotions, raises, retirement and odd jobs.
- **Relationships:** family, friends, dating, engagement, weddings, kids or adoption, divorce, pets and exes.
- **Health:** 33 diseases, including country-specific ones like malaria and dengue. See a doctor, age, and die.
- **Crime & justice:** 11 crimes. Plead guilty, or fight the charges with a public defender or a hired lawyer. Prisons have three security levels.
- **Prison life:** respect, gangs, prison jobs, rehab programs, parole hearings, appeals, bribing guards, and prison events (contraband, gang wars, visitors, tunnels).
- **Minigames:**
  - *Escape:* a turn-based maze where guards patrol and chase you on sight, and you must reach the gate before sunrise.
  - *Riot:* knock out guards as they pop up without hitting fellow inmates.
  - A successful escape makes you a fugitive until the police catch you or you turn yourself in.
- **Assets:** houses (cash or mortgage), cars, debt and net worth.
- **Generations:** continue as your child after you die and inherit the estate. Your family tree is tracked.

## Files
- `index.html`: layout
- `style.css`: mobile-first UI
- `js/data.js`: names, countries and school systems, appearance data, careers, diseases, assets, crimes
- `js/appearance.js`: random/inherited looks and SVG avatars
- `js/school.js`: school stages, national exams and grading, university admissions
- `js/events.js`: random yearly events (general, country-specific, prison)
- `js/prison.js`: crimes, trials, prison life, parole, fugitives
- `js/minigames.js`: escape and riot minigames
- `js/game.js`: game engine, menus, modals, rendering, saving
- `tools/build_artifact.py`: bundles everything into `dist/lifetime.html`, a single-file version of the game
