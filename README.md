# Lifetime 🌱

A text-based life simulator inspired by the classic "life sim" genre. Live a whole life one year at a time, from birth to death, and see where your choices take you.

**Play:** open `index.html` in any modern browser. There's no build step and no dependencies. Your progress saves automatically to `localStorage`.

## Features
- **Birth & family:** random or custom name, gender and country (12 countries with local names), plus parents with jobs and siblings.
- **Age up:** a big green button advances one year. You get random events with choices (50+ events, age-gated from toddler to retiree) and a running life log.
- **Stats:** Happiness, Health, Smarts and Looks, plus hidden karma.
- **Education:** elementary → middle → high school, university (12 majors), and law, medical or business school. Pay with parents, student loans, savings or scholarships. You can drop out or get a GED.
- **Careers:** 20 career tracks with education/major/record requirements, interviews with questions, part-time jobs for teens and students, performance, promotions, raises, getting fired, retirement and pension. Kids can do odd jobs.
- **Relationships:** parents, siblings, friends, dating (men or women), proposing, weddings, marriage, divorce, kids (or adoption), pets and exes. Every relationship has a meter and its own set of interactions.
- **Activities:** gym, library, meditation, doctor and disease treatment, plastic surgery, vacations, casino, lottery, pet store, driving test, emigration.
- **Crime & prison:** five crimes with risk and reward, sentencing, plus prison activities (workout, appeal, riot, escape).
- **Assets:** buy houses (cash or mortgage) and cars, see appreciation and depreciation, renovate, sell, and track debt and net worth.
- **Health & death:** diseases, aging and mortality, a death screen with your life summary and a ribbon.
- **Generations:** when you die, continue as one of your children and inherit the estate. A family tree is tracked in your profile.

## Files
- `index.html`: layout
- `style.css`: mobile-first UI
- `js/data.js`: names, countries, careers, diseases, assets, crimes
- `js/events.js`: random yearly events
- `js/game.js`: game engine, menus, modals, rendering, saving
