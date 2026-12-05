# Improving settlement building and social decisions

Start by making the next day predictable enough to plan. The Work app already shows food reserves, building progress, and raid pressure. It can put those facts together so the player can weigh a cabin against gate repairs or a hunting shift against kitchen staffing. In Oral, the same principle applies to social choices. Show the event behind a relationship change, then let the player decide whether to intervene.

## Building and work

| Priority | Current behavior | Proposed change |
| --- | --- | --- |
| 1. Make forecasts match work | The daytime simulation sends injured settlers to rest. The end-of-day calculation explicitly excludes injuries for some jobs, while others still count those workers. Both the building animation and the nightly calculation select the first eligible site. | Use one crew and target calculation for the Work app, the world animation, and the nightly result. Show eligible builders, remaining creation points, and an estimate such as “1–2 workdays with this crew.” Explain delays in the daily report. |
| 2. Let the player set the next priority | Assigning a builder sends them to the first unfinished eligible project. The player can see its progress and available timber in the Work app. | Add **Prioritize** to unfinished projects. Surface urgent needs such as a damaged gate or residents without beds, with the reason beside each suggestion. Keep the choice in the player's hands and show what moves back in the queue. |
| 3. Explain the cost of a placement | The hammer shows cost, research locks, and placement errors. The Work app tracks food and wealth separately. | Before placement, show the material balance afterward, any beds or services added, and whether completion crosses a raid-size threshold. Warn if a footprint blocks access to the gate or a shared station. Keep routine previews on the existing build panel. |

Use the same settlement data for advice and execution. For example, a player with one healthy builder, a damaged gate, and a queued cabin should see which job will get work tonight, how much timber will be spent, and what changes when the cabin is prioritized. The next nightly report should reconcile those figures. [Work, gate, and build logic](../web/template.html)

## Relationships and social choices

| Priority | Current behavior | Proposed change |
| --- | --- | --- |
| 1. Show what changed the relationship | Oral shows current relationship totals. Chats, shared homes, and delivered notes can change those totals, and the largest events already appear in the settlement log. | Add the last few relevant events to each relationship row, with a cause and direction such as “Agreed about gate repairs · improved.” Track friendship and romantic interest separately so the outcome is legible. |
| 2. Give conversations a reason | The simulation favors nearby settlers, housemates, friends, and partners when choosing whom to talk to. Topics already draw on traits, work, food, and existing relationships. | Let a few real events take priority over generic topics. Returning with a good haul could prompt thanks from a cook. A delayed cabin could prompt frustration from a settler still sleeping on the floor. Add a cooldown per pair and topic so the same conversation does not dominate the day. |
| 3. Give the player ways to respond | The player can chat, give requested food, carry messages, and change housing or job assignments. | Offer small, situational choices such as hearing each side after an argument, inviting an isolated settler to share a meal, or changing a tense housemate arrangement. Show the likely immediate effect and let characters' traits and history determine their response. |

Record social effects when the relevant exchange happens. The current conversation cleanup can apply the outcome even when a phase change interrupts the chat. Fixing that before exposing causal history will make the new history trustworthy. [Social simulation and Oral profiles](../web/template.html)

## Suggested rollout

1. **Make the daily report accountable.** Count only eligible workers, explain why planned work stalled, and add a short relationship history. Check that going away, getting injured, or loading a save produces the same result in the UI and the simulation.
2. **Add choices to the existing Work and Oral screens.** Prototype project priority, a compact cost-and-benefit preview, and one social intervention tied to a real event. Test these on a settlement with scarce timber, a damaged gate, and two settlers who share a home.
3. **Tune after playtesting.** Ask players to predict which project will progress, why a relationship changed, and what action they can take. Check those answers against the next in-game report. Tune the recommendations if players repeatedly pick the same opening regardless of food, shelter, or raid conditions.
