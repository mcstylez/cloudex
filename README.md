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
- **Politics (opt-in):** politics stays hidden until you get into it, through a random invitation or Menu → Get into politics. Even then, only presidential or head-of-government elections interrupt you; local and legislative races run quietly in the background unless you're on the ballot. Each of the 26 countries has its own system.
  - **Systems:** presidential, parliamentary, semi-presidential, one-party (China) and dominant-party (Russia, Egypt).
  - **Electoral rules:** first-past-the-post, party lists, mixed systems and MMP, with real seat counts and thresholds, two-round presidential runoffs, term limits, voting ages and compulsory voting.
  - **Offices:** city council, mayor (appointed in the Netherlands), regional office (Governor, Premier, Minister-President, Chief Minister, …), national legislator for your constituency or district (or a party-list seat), cabinet minister, party leader, and head of government.
  - **The whole country is simulated:** every seat is decided at each election, coalitions are formed, an election map shows districts by city and region, and parties' polling shifts year to year.
  - **Parties:** join one of the fictional, country-flavoured parties, or found your own (pick a name and ideology), then grow it with recruiting, rallies and media blitzes.
  - **Campaigning:** fundraise, knock on doors, hold rallies, run ads, run a social media campaign, and debate. Reputation, money, party popularity, fame and looks all affect your vote share.
  - **Laws change gameplay:** tax (your take-home pay), healthcare (doctor costs), tuition, minimum wage, cannabis, policing (crime risk), climate, housing, immigration and pensions. Governments you didn't elect pass laws too.
  - **Office life:** approval ratings, scandals, lobbyists, protests, disasters, coalition crises and summits.
  - **China:** climb party ranks from Village Official to General Secretary, build guanxi, and dodge anti-corruption probes.
  - **Dominant-party states:** opposition politicians face raids and arrests.
- **Social media:** a fame stat that helps in politics, dating and acting. Each platform plays differently:
  - *YouTube:* long-form uploads in 8 categories, honest vs clickbait thumbnails, a monetization threshold, community strikes, collabs, and a back catalog that keeps earning for years.
  - *TikTok:* new trends every year (some dangerous), very random virality and For You page hits, LIVE gifts, Creator Rewards, and followers that drop fast if you stop posting.
  - *Instagram:* looks-driven post types (fake travel photos can get exposed), engagement rate, buying fake followers and purges, negotiable brand deals, and verification.
  - *Twitch:* live streams with categories and stream lengths that drain stamina, concurrent viewers, Affiliate and Partner tiers, recurring subs, chat moments (troll raids, raids, donations) and strict bans.
  - *Kick:* a smaller audience but a 95% revenue split, gambling and controversial IRL streams, and exclusive contract offers that pull you off Twitch.
- **Cult DLC** (Activities → Cult, 18+): found your own movement.
  - **Setup:** name it, choose your title, choose what to believe in (the Holy Sandwich, the Cosmic Cat Council, the Quantum Potato…), pick a sacred object to pray to, choose **3 silly rules** (colander hats, walking backwards on Tuesdays…) and buy your first commune.
  - **Growth:** recruit by preaching, flyers, livestreams, billboards, talk shows and tours. Bigger communes attract more people and have room for more followers, and people you can't fit get turned away.
  - **Worship:** pray to your object, give sermons, throw feasts, hold 10 ridiculous rituals (Midnight Chicken Dance, Silent Disco Ascension…), mingle with followers and get to know notable members, who have quirks and loyalty.
  - **Money:** collection plates, merch, Blessed Tap Water, paid retreats and books fill a treasury. You can move cash to your own account.
  - **Commune:** upgrade from living room to private island to hollowed-out volcano, and buy 17 lavish expansions such as the Hot Tub of Truth, a gold statue of yourself, a moat with sharks, robot butlers, a pyramid and a spiritual water park.
  - **Meters:** belief, followers vs capacity, treasury, police attention and mistreatment. Followers leave, and some of them badmouth you.
  - **Wacky events:** 35+, including alien abductions, a pizza guy mistaken for a messiah, chicken uprisings, a pink moon, rival dance-offs, tax inspectors and a time traveler.
  - **Consequences:** kind cults are safe. If you mistreat people or silence those who leave and speak out, police attention builds and can end in a **police siege**. Followers are killed and you have a 50/50 chance of dying. You can surrender, negotiate or escape through a bunker tunnel.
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
- `js/politics-data.js`: political systems, parties and issues for every country
- `js/politics.js`: elections, offices, parties, laws and political events
- `js/social.js`: social media platforms
- `js/cult-data.js` and `js/cult.js`: the cult DLC
- `js/game.js`: game engine, menus, modals, rendering, saving
- `tools/build_artifact.py`: bundles everything into `dist/lifetime.html`, a single-file version of the game
