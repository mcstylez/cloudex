/**
 * Main HUD: menu button, room plaque, build (hammer) and settings buttons,
 * build toolbar, interaction prompt and toasts.
 */
import { events } from '../core/events';
import { byId } from '../core/util';
import { Icons } from '../art/icons';
import { Catalog } from '../data/catalog';
import type { Game } from '../app/game';
import { Tooltip } from './tooltip';

export class HUD {
  private toastTimer: ReturnType<typeof setTimeout> | undefined;
  private hintTimer: ReturnType<typeof setTimeout> | undefined;

  constructor(private game: Game) {
    document.querySelectorAll<HTMLImageElement>('img[data-icon]').forEach((img) => (img.src = Icons.url(img.dataset.icon!)));
    byId('room-name').textContent = game.room.name;

    byId('btn-menu').addEventListener('click', (e) => {
      const b = e.currentTarget as HTMLElement;
      b.classList.add('pressed');
      setTimeout(() => b.classList.remove('pressed'), 140);
      this.toast('The main menu is coming soon');
    });
    byId('btn-build').addEventListener('click', () => game.toggleBuild());
    byId('btn-settings').addEventListener('click', () => game.toggleSettings());
    byId('bb-rotate').addEventListener('click', () => game.build.rotate());
    byId('bb-remove').addEventListener('click', () => {
      if (!game.build.discardHeld()) game.build.removeHovered();
    });
    byId('bb-cancel').addEventListener('click', () => {
      if (!game.build.cancel()) game.toggleBuild(false);
    });

    events.on('build:toggled', ({ active }) => {
      const btn = byId('btn-build');
      btn.classList.toggle('active', active);
      btn.setAttribute('aria-pressed', String(active));
      btn.dataset.tip = active ? 'Exit Build Mode' : 'Build Mode';
      byId('build-bar').classList.toggle('open', active);
      byId('build-bar').setAttribute('aria-hidden', String(!active));
      Tooltip.refresh();
      this.updateBuildBar();
    });
    events.on('build:held', () => this.updateBuildBar());
    events.on('toast', ({ text, bad }) => this.toast(text, bad));
    events.on('player:moved', () => this.fadeHint());
  }

  private fadeHint(): void {
    if (this.hintTimer) return;
    this.hintTimer = setTimeout(() => byId('controls-hint').classList.add('faded'), 6000);
  }

  updateBuildBar(): void {
    const b = this.game.build;
    const held = b.held;
    (byId('bb-rotate') as HTMLButtonElement).disabled = held ? held.def.rot === 1 : !b.hover;
    (byId('bb-remove') as HTMLButtonElement).disabled = !held && !b.hover;
    const hint = byId('bb-hint');
    if (held) {
      const def = held.def;
      let extra =
        def.layer === 'wall' ? 'Hangs on the back wall' : def.layer === 'rug' ? 'Rugs can be walked on' : def.layer === 'small' ? 'Place on a table or the floor' : def.backWall ? 'Back wall only' : 'Click to place';
      if (b.target && !b.target.ok) extra = `<span style="color:var(--bad)">${b.target.reason}</span>`;
      hint.innerHTML = `<b>${def.name}</b> · ${extra}`;
    } else if (b.hover) {
      const it = this.game.room.get(b.hover);
      const def = it && Catalog.get(it.id);
      hint.innerHTML = def ? `<b>${def.name}</b> · Click to move · R rotate · Right-click remove` : '';
    } else hint.innerHTML = 'Pick furniture from the catalogue, or click an item to move it';
  }

  toast(text: string, bad = false): void {
    const t = byId('toast');
    t.textContent = text;
    t.classList.toggle('bad', bad);
    t.classList.add('show');
    clearTimeout(this.toastTimer);
    this.toastTimer = setTimeout(() => t.classList.remove('show'), 1800);
  }

  /** Contextual "E" prompt above the interactable the player is facing. */
  showPrompt(text: string | null, wx = 0, wy = 0): void {
    const p = byId('prompt');
    if (!text) {
      p.classList.remove('show');
      return;
    }
    const c = this.game.renderer.worldToClient(wx, wy);
    byId('prompt-text').textContent = text;
    p.style.left = Math.round(c.x) + 'px';
    p.style.top = Math.round(c.y - 4) + 'px';
    p.classList.add('show');
  }
}
