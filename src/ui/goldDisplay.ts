/**
 * Gold bar counter in the HUD. Animates the number and floats +/- deltas.
 */
import { events } from '../core/events';
import { byId } from '../core/util';
import type { Game } from '../app/game';

export class GoldDisplay {
  private shown: number;
  private raf = 0;

  constructor(game: Game) {
    this.shown = game.economy.wallet.gold;
    byId('gold-amount').textContent = this.format(this.shown);
    events.on('wallet:changed', ({ gold, delta }) => {
      this.animateTo(gold);
      if (delta) this.float(delta);
    });
  }

  private format(n: number): string {
    return Math.round(n).toLocaleString('en-GB');
  }

  private animateTo(target: number): void {
    cancelAnimationFrame(this.raf);
    const from = this.shown,
      start = performance.now(),
      dur = 450;
    const el = byId('gold-amount');
    const box = byId('gold-display');
    box.classList.remove('bump');
    void box.offsetWidth; // restart the CSS animation
    box.classList.add('bump');
    const step = (now: number) => {
      const t = Math.min(1, (now - start) / dur);
      this.shown = from + (target - from) * (1 - Math.pow(1 - t, 3));
      el.textContent = this.format(this.shown);
      if (t < 1) this.raf = requestAnimationFrame(step);
    };
    this.raf = requestAnimationFrame(step);
  }

  private float(delta: number): void {
    const f = document.createElement('span');
    f.className = 'gold-float ' + (delta > 0 ? 'gain' : 'loss');
    f.textContent = (delta > 0 ? '+' : '−') + Math.abs(delta);
    byId('gold-display').appendChild(f);
    setTimeout(() => f.remove(), 1200);
  }
}
