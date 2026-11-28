/**
 * Furniture catalogue panel.
 *
 *  Owned – furniture the player owns; shows how many are in storage. Selecting
 *          an item hands it to build mode as the held item.
 *  Shop  – the whole catalogue with gold-bar prices; buying adds a copy to
 *          storage.
 */
import { events } from '../core/events';
import { byId } from '../core/util';
import { Icons } from '../art/icons';
import { Catalog, type ItemDef } from '../data/catalog';
import { thumbnail } from '../render/sprites';
import type { Game } from '../app/game';

type Mode = 'owned' | 'shop';

export class CatalogPanel {
  private mode: Mode = 'owned';
  private category = 'all';
  private selected: string | null = null;
  private thumbs = new Map<string, HTMLCanvasElement>();
  private dirty = false;

  constructor(private game: Game) {
    this.buildTabs();
    this.renderGrid(true);
    events.on('build:toggled', ({ active }) => {
      byId('catalog').classList.toggle('open', active);
      byId('catalog').setAttribute('aria-hidden', String(!active));
      if (active) this.renderGrid(true);
    });
    events.on('build:held', ({ id }) => {
      if (this.mode === 'owned') this.select(id);
      this.refresh();
    });
    // storage counts change whenever furniture is placed, removed or bought
    for (const e of ['furniture:placed', 'furniture:removed', 'inventory:changed', 'wallet:changed', 'room:reset'] as const) events.on(e, () => this.refresh());
    byId('cat-scroll').addEventListener('wheel', (e) => e.stopPropagation(), { passive: true });
    document.querySelectorAll<HTMLButtonElement>('.cat-mode').forEach((b) =>
      b.addEventListener('click', () => this.setMode(b.dataset.mode as Mode)),
    );
    byId('cf-buy').addEventListener('click', () => this.buySelected());
  }

  setMode(mode: Mode): void {
    if (mode === this.mode) return;
    this.mode = mode;
    this.selected = null;
    document.querySelectorAll<HTMLElement>('.cat-mode').forEach((b) => {
      b.classList.toggle('active', b.dataset.mode === mode);
      b.setAttribute('aria-selected', String(b.dataset.mode === mode));
    });
    byId('catalog').classList.toggle('shop', mode === 'shop');
    this.buildTabs();
    this.renderGrid(true);
  }

  /** Batch re-renders triggered by game events into one per frame. */
  private refresh(): void {
    if (this.dirty) return;
    this.dirty = true;
    requestAnimationFrame(() => {
      this.dirty = false;
      this.buildTabs();
      this.renderGrid(false);
    });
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

  private visibleItems(cat: string): ItemDef[] {
    const inv = this.game.economy.inventory;
    return Catalog.items.filter((i) => (cat === 'all' || i.cat === cat) && (this.mode === 'shop' || inv.ownedCount(i.id) > 0));
  }

  private buildTabs(): void {
    const nav = byId('cat-tabs');
    nav.innerHTML = '';
    for (const c of Catalog.CATEGORIES) {
      const n = this.visibleItems(c.id).length;
      const b = document.createElement('button');
      b.className = 'cat-tab' + (c.id === this.category ? ' active' : '') + (n === 0 ? ' empty' : '');
      b.dataset.tip = c.name;
      b.dataset.tipSub = this.mode === 'owned' ? `${n} owned` : `${n} for sale`;
      b.setAttribute('role', 'tab');
      b.setAttribute('aria-label', c.name);
      b.appendChild(this.canvasCopy(this.thumb(Catalog.def(c.icon), 30)));
      b.addEventListener('click', () => {
        this.category = c.id;
        nav.querySelectorAll('.cat-tab').forEach((x) => x.classList.toggle('active', x === b));
        this.renderGrid(true);
      });
      nav.appendChild(b);
    }
  }

  private renderGrid(animate: boolean): void {
    const grid = byId('cat-grid');
    const scroll = byId('cat-scroll');
    const keepScroll = animate ? 0 : scroll.scrollTop;
    grid.innerHTML = '';
    const econ = this.game.economy;
    const cat = Catalog.CATEGORIES.find((c) => c.id === this.category)!;
    const list = this.visibleItems(this.category);
    byId('cat-name').textContent = cat.name;
    byId('cat-count').textContent = this.mode === 'owned' ? `${list.length} owned` : `${list.length} for sale`;

    if (!list.length) {
      const empty = document.createElement('div');
      empty.className = 'cat-empty';
      empty.innerHTML = `<p>You don't own any ${cat.id === 'all' ? 'furniture' : cat.name.toLowerCase()} yet.</p>`;
      const go = document.createElement('button');
      go.className = 'btn';
      go.innerHTML = `<img src="${Icons.url('goldBar')}" alt="" />Visit the shop`;
      go.addEventListener('click', () => this.setMode('shop'));
      empty.appendChild(go);
      grid.appendChild(empty);
    }

    list.forEach((def, i) => {
      const card = document.createElement('button');
      card.className = 'cat-card';
      card.dataset.id = def.id;
      if (animate) card.style.animationDelay = Math.min(i * 14, 300) + 'ms';
      else card.style.animation = 'none';
      const size = def.layer === 'wall' ? `${def.w}w` : `${def.w}×${def.h}`;
      let badge = '',
        foot = '';
      if (this.mode === 'owned') {
        const avail = econ.available(def.id);
        badge = avail > 0 ? `<span class="tag stock">×${avail}</span>` : `<span class="tag placed">Placed</span>`;
        if (avail === 0) card.classList.add('depleted');
      } else {
        const owned = econ.inventory.ownedCount(def.id);
        if (owned) badge = `<span class="tag stock">Owned ×${owned}</span>`;
        if (!econ.wallet.canAfford(def.price)) card.classList.add('unaffordable');
        foot = `<span class="price"><img src="${Icons.url('goldBar')}" alt="" />${def.price}</span>`;
      }
      card.innerHTML = `<div class="thumb"></div><span class="size">${size}</span>${badge}<span class="name">${def.name}</span>${foot}`;
      card.querySelector('.thumb')!.appendChild(this.canvasCopy(this.thumb(def, 72)));
      card.addEventListener('click', () => this.onCard(def));
      card.addEventListener('pointerenter', () => this.showInfo(def));
      card.addEventListener('pointerleave', () => this.showInfo(this.selected ? Catalog.def(this.selected) : null));
      grid.appendChild(card);
    });
    this.markSelected();
    this.showInfo(this.selected ? Catalog.def(this.selected) : null);
    scroll.scrollTop = keepScroll;
  }

  private onCard(def: ItemDef): void {
    if (this.mode === 'shop') {
      this.select(def.id);
      return;
    }
    if (this.game.economy.available(def.id) <= 0) {
      events.emit('toast', { text: `All your ${def.name}s are placed – click one in the room to move it` });
      return;
    }
    this.game.build.selectFromCatalog(def.id);
    this.select(def.id);
  }

  private select(id: string | null): void {
    this.selected = id;
    this.markSelected();
    this.showInfo(id ? (Catalog.get(id) ?? null) : null);
  }

  private markSelected(): void {
    document.querySelectorAll<HTMLElement>('.cat-card').forEach((c) => c.classList.toggle('selected', c.dataset.id === this.selected));
  }

  private buySelected(): void {
    if (!this.selected) return;
    const def = Catalog.def(this.selected);
    const res = this.game.economy.buy(def.id);
    if (res.ok) events.emit('toast', { text: `Bought ${def.name} – it's waiting in storage` });
    else events.emit('toast', { text: res.reason ?? "Can't buy that", bad: true });
  }

  private showInfo(def: ItemDef | null): void {
    const cv = byId<HTMLCanvasElement>('cf-canvas');
    const g = cv.getContext('2d')!;
    g.clearRect(0, 0, cv.width, cv.height);
    const buy = byId<HTMLButtonElement>('cf-buy');
    if (!def) {
      byId('cf-name').textContent = 'Select an item';
      byId('cf-desc').textContent = this.mode === 'shop' ? 'Browse furniture and buy it with gold bars.' : 'Choose furniture from storage to place it in your room.';
      buy.hidden = true;
      return;
    }
    g.imageSmoothingEnabled = false;
    g.drawImage(this.thumb(def, 48), 0, 0);
    byId('cf-name').textContent = def.name;
    const size = def.layer === 'wall' ? `${def.w} wall slot${def.w > 1 ? 's' : ''}` : `${def.w}×${def.h} tiles`;
    byId('cf-desc').textContent = `${def.desc} (${size}${def.rot > 1 ? ' · Rotatable' : ''})`;
    const showBuy = this.mode === 'shop' && def.id === this.selected;
    buy.hidden = !showBuy;
    if (showBuy) {
      const can = this.game.economy.wallet.canAfford(def.price);
      buy.disabled = !can;
      byId('cf-buy-label').textContent = can ? `Buy for ${def.price}` : `Need ${def.price}`;
    }
  }
}
