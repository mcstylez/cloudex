/**
 * Furniture catalogue panel: category tabs, illustrated item cards and an
 * info footer. Selecting an item hands it to build mode as the held item.
 */
import { events } from '../core/events';
import { byId } from '../core/util';
import { Catalog, type ItemDef } from '../data/catalog';
import { thumbnail } from '../render/sprites';
import type { Game } from '../app/game';

export class CatalogPanel {
  private category = 'all';
  private thumbs = new Map<string, HTMLCanvasElement>();

  constructor(private game: Game) {
    this.buildTabs();
    this.renderGrid();
    events.on('build:toggled', ({ active }) => {
      byId('catalog').classList.toggle('open', active);
      byId('catalog').setAttribute('aria-hidden', String(!active));
    });
    events.on('build:held', ({ id }) => this.markSelected(id));
    byId('cat-scroll').addEventListener('wheel', (e) => e.stopPropagation(), { passive: true });
  }

  private thumb(def: ItemDef, size: number): HTMLCanvasElement {
    const key = def.id + '@' + size;
    let t = this.thumbs.get(key);
    if (!t) this.thumbs.set(key, (t = thumbnail(def, size)));
    return t;
  }
  private canvasCopy(src: HTMLCanvasElement): HTMLCanvasElement {
    const cv = document.createElement('canvas');
    cv.width = src.width;
    cv.height = src.height;
    cv.getContext('2d')!.drawImage(src, 0, 0);
    return cv;
  }

  private buildTabs(): void {
    const nav = byId('cat-tabs');
    nav.innerHTML = '';
    for (const c of Catalog.CATEGORIES) {
      const b = document.createElement('button');
      b.className = 'cat-tab' + (c.id === this.category ? ' active' : '');
      b.dataset.tip = c.name;
      const n = c.id === 'all' ? Catalog.items.length : Catalog.items.filter((i) => i.cat === c.id).length;
      b.dataset.tipSub = `${n} items`;
      b.setAttribute('role', 'tab');
      b.setAttribute('aria-label', c.name);
      b.appendChild(this.canvasCopy(this.thumb(Catalog.def(c.icon), 30)));
      b.addEventListener('click', () => {
        this.category = c.id;
        nav.querySelectorAll('.cat-tab').forEach((x) => x.classList.toggle('active', x === b));
        this.renderGrid();
      });
      nav.appendChild(b);
    }
  }

  private renderGrid(): void {
    const grid = byId('cat-grid');
    grid.innerHTML = '';
    const cat = Catalog.CATEGORIES.find((c) => c.id === this.category)!;
    const list = Catalog.items.filter((i) => this.category === 'all' || i.cat === this.category);
    byId('cat-name').textContent = cat.name;
    byId('cat-count').textContent = list.length + (list.length === 1 ? ' item' : ' items');
    list.forEach((def, i) => {
      const card = document.createElement('button');
      card.className = 'cat-card';
      card.dataset.id = def.id;
      card.style.animationDelay = Math.min(i * 14, 300) + 'ms';
      const size = def.layer === 'wall' ? `${def.w}w` : `${def.w}×${def.h}`;
      const tag = def.layer === 'rug' ? 'Rug' : def.layer === 'wall' ? 'Wall' : def.layer === 'small' ? 'Small' : def.light ? 'Light' : '';
      card.innerHTML = `<div class="thumb"></div><span class="size">${size}</span>${tag ? `<span class="tag">${tag}</span>` : ''}<span class="name">${def.name}</span>`;
      card.querySelector('.thumb')!.appendChild(this.canvasCopy(this.thumb(def, 72)));
      card.addEventListener('click', () => {
        this.game.build.selectFromCatalog(def.id);
        this.showInfo(def);
      });
      card.addEventListener('pointerenter', () => this.showInfo(def));
      card.addEventListener('pointerleave', () => this.showInfo(this.game.build.held?.def ?? null));
      grid.appendChild(card);
    });
    const h = this.game.build.held;
    this.markSelected(h && !h.src ? h.def.id : null);
    byId('cat-scroll').scrollTop = 0;
  }

  private markSelected(id: string | null): void {
    document.querySelectorAll<HTMLElement>('.cat-card').forEach((c) => c.classList.toggle('selected', c.dataset.id === id));
    if (id) this.showInfo(Catalog.get(id) ?? null);
  }

  private showInfo(def: ItemDef | null): void {
    const cv = byId<HTMLCanvasElement>('cf-canvas');
    const g = cv.getContext('2d')!;
    g.clearRect(0, 0, cv.width, cv.height);
    if (!def) {
      byId('cf-name').textContent = 'Select an item';
      byId('cf-desc').textContent = 'Choose furniture to place it in your room.';
      return;
    }
    g.imageSmoothingEnabled = false;
    g.drawImage(this.thumb(def, 48), 0, 0);
    byId('cf-name').textContent = def.name;
    const size = def.layer === 'wall' ? `${def.w} wall slot${def.w > 1 ? 's' : ''}` : `${def.w}×${def.h} tiles`;
    byId('cf-desc').textContent = `${def.desc} (${size}${def.rot > 1 ? ' · Rotatable' : ''})`;
  }
}
