/**
 * Quest board dialog, opened by using a placed Quest Board. Quests are not
 * implemented yet; the board shows the empty state and the notice slots that
 * quest data (from the server, later) will fill.
 */
import { byId } from '../core/util';
import type { Game } from '../app/game';

export class QuestPanel {
  open = false;

  constructor(private game: Game) {
    byId('quest-close').addEventListener('click', () => this.setOpen(false));
    byId('quest-panel').addEventListener('pointerdown', (e) => {
      if (e.target === e.currentTarget) this.setOpen(false);
    });
  }

  setOpen(open: boolean): void {
    if (open === this.open) return;
    this.open = open;
    const el = byId('quest-panel');
    el.classList.toggle('open', open);
    el.setAttribute('aria-hidden', String(!open));
    if (open) this.game.hud.showPrompt(null);
  }
}
