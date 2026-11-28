/**
 * Room settings panel (Y): lighting controls, wallpaper and flooring pickers
 * with live previews, and room reset.
 */
import { events } from '../core/events';
import { byId } from '../core/util';
import { Icons } from '../art/icons';
import { FLOORS, WALLPAPERS, floorPreview, wallpaperPreview } from '../art/roomArt';
import type { Game } from '../app/game';

interface SwatchGroup {
  box: HTMLElement;
  list: { id: string; name: string }[];
  current: () => string;
  label: HTMLElement;
}

export class SettingsPanel {
  open = false;
  private groups: SwatchGroup[] = [];
  private resetTimer: ReturnType<typeof setTimeout> | undefined;

  constructor(private game: Game) {
    const room = game.room;
    byId('settings-close').addEventListener('click', () => game.toggleSettings(false));
    byId('toggle-master').addEventListener('click', () => game.setMasterLight(!room.lighting.master));

    const bright = byId<HTMLInputElement>('range-bright'),
      temp = byId<HTMLInputElement>('range-temp');
    bright.addEventListener('input', () => room.setLighting({ brightness: +bright.value / 100 }));
    temp.addEventListener('input', () => room.setLighting({ temperature: +temp.value }));
    for (const r of [bright, temp]) r.addEventListener('change', () => r.blur());

    byId('lamps-on').addEventListener('click', () => game.setAllLamps(true));
    byId('lamps-off').addEventListener('click', () => game.setAllLamps(false));

    this.groups.push(this.swatches('wall-swatches', 'val-wall', WALLPAPERS, (id) => wallpaperPreview(id, 48, 40), () => room.wallpaper, (id) => room.setWallpaper(id)));
    this.groups.push(this.swatches('floor-swatches', 'val-floor', FLOORS, (id) => floorPreview(id, 48), () => room.floor, (id) => room.setFloor(id)));

    const reset = byId('btn-reset');
    reset.addEventListener('click', () => {
      if (!reset.classList.contains('confirm')) {
        reset.classList.add('confirm');
        byId('reset-label').textContent = 'Click again to confirm';
        clearTimeout(this.resetTimer);
        this.resetTimer = setTimeout(() => this.disarmReset(), 3000);
        return;
      }
      this.disarmReset();
      game.resetRoom();
    });

    for (const e of ['room:lighting', 'room:wallpaper', 'room:floor', 'room:reset'] as const) events.on(e, () => this.sync());
    this.sync();
  }

  private disarmReset(): void {
    byId('btn-reset').classList.remove('confirm');
    byId('reset-label').textContent = 'Reset to original layout';
  }

  private swatches(
    boxId: string,
    labelId: string,
    list: { id: string; name: string }[],
    preview: (id: string) => HTMLCanvasElement,
    current: () => string,
    apply: (id: string) => void,
  ): SwatchGroup {
    const box = byId(boxId);
    box.innerHTML = '';
    for (const item of list) {
      const b = document.createElement('button');
      b.className = 'swatch';
      b.dataset.id = item.id;
      b.dataset.tip = item.name;
      b.setAttribute('aria-label', item.name);
      b.appendChild(preview(item.id));
      b.addEventListener('click', () => apply(item.id));
      box.appendChild(b);
    }
    return { box, list, current, label: byId(labelId) };
  }

  setOpen(open: boolean): void {
    this.open = open;
    byId('settings').classList.toggle('open', open);
    byId('settings').setAttribute('aria-hidden', String(!open));
    byId('btn-settings').classList.toggle('selected', open);
    if (!open) this.disarmReset();
    this.sync();
  }

  sync(): void {
    const L = this.game.room.lighting;
    byId('toggle-master').setAttribute('aria-checked', String(L.master));
    byId<HTMLImageElement>('master-icon').src = Icons.url(L.master ? 'bulbOn' : 'bulbOff');
    const b = byId<HTMLInputElement>('range-bright'),
      t = byId<HTMLInputElement>('range-temp');
    b.value = String(Math.round(L.brightness * 100));
    t.value = String(L.temperature);
    b.style.setProperty('--fill', b.value + '%');
    byId('val-bright').textContent = b.value + '%';
    byId('val-temp').textContent = Math.round(L.temperature / 50) * 50 + 'K';
    for (const g of this.groups) {
      const cur = g.current();
      g.box.querySelectorAll<HTMLElement>('.swatch').forEach((s) => s.classList.toggle('selected', s.dataset.id === cur));
      g.label.textContent = g.list.find((x) => x.id === cur)?.name ?? '';
    }
  }
}
