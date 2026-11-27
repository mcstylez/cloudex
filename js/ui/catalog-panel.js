/*
 * Furniture catalogue panel: category tabs, illustrated item cards and an
 * info footer. Selecting an item hands it to build mode as the held item.
 */
(function (HS) {
  'use strict';
  const $ = (id) => document.getElementById(id);
  const Cat = HS.Catalog;

  const CatalogPanel = {
    init(game) {
      this.game = game;
      this.category = 'all';
      this.thumbs = {};
      this.buildTabs();
      this.renderGrid();
      HS.events.on('build:toggled', ({ active }) => this.setOpen(active));
      HS.events.on('build:held', ({ id }) => this.markSelected(id));
      // wheel over the panel scrolls the list, never the page
      $('cat-scroll').addEventListener('wheel', (e) => e.stopPropagation(), { passive: true });
    },
    setOpen(open) {
      $('catalog').classList.toggle('open', open);
      $('catalog').setAttribute('aria-hidden', String(!open));
    },
    thumb(def, size) {
      const key = def.id + '@' + size;
      if (!this.thumbs[key]) this.thumbs[key] = HS.Sprites.thumb(def, size);
      return this.thumbs[key];
    },
    buildTabs() {
      const nav = $('cat-tabs');
      nav.innerHTML = '';
      for (const c of Cat.CATEGORIES) {
        const b = document.createElement('button');
        b.className = 'cat-tab' + (c.id === this.category ? ' active' : '');
        b.dataset.tip = c.name;
        b.dataset.tipSub = c.id === 'all' ? `${Cat.items.length} items` : `${Cat.items.filter((i) => i.cat === c.id).length} items`;
        b.setAttribute('role', 'tab');
        b.setAttribute('aria-label', c.name);
        const cv = document.createElement('canvas');
        const t = this.thumb(Cat.get(c.icon), 30);
        cv.width = t.width;
        cv.height = t.height;
        cv.getContext('2d').drawImage(t, 0, 0);
        b.appendChild(cv);
        b.addEventListener('click', () => {
          this.category = c.id;
          nav.querySelectorAll('.cat-tab').forEach((x) => x.classList.toggle('active', x === b));
          this.renderGrid();
        });
        nav.appendChild(b);
      }
    },
    renderGrid() {
      const grid = $('cat-grid');
      grid.innerHTML = '';
      const cat = Cat.CATEGORIES.find((c) => c.id === this.category);
      const list = Cat.items.filter((i) => this.category === 'all' || i.cat === this.category);
      $('cat-name').textContent = cat.name;
      $('cat-count').textContent = list.length + (list.length === 1 ? ' item' : ' items');
      list.forEach((def, i) => {
        const card = document.createElement('button');
        card.className = 'cat-card';
        card.dataset.id = def.id;
        card.style.animationDelay = Math.min(i * 14, 300) + 'ms';
        const s = def.layer === 'wall' ? `${def.w}w` : `${def.w}×${def.h}`;
        const tag = def.layer === 'rug' ? 'Rug' : def.layer === 'wall' ? 'Wall' : def.layer === 'small' ? 'Small' : def.light ? 'Light' : '';
        card.innerHTML = `<div class="thumb"></div><span class="size">${s}</span>${tag ? `<span class="tag">${tag}</span>` : ''}<span class="name">${def.name}</span>`;
        const cv = document.createElement('canvas');
        const t = this.thumb(def, 72);
        cv.width = t.width;
        cv.height = t.height;
        cv.getContext('2d').drawImage(t, 0, 0);
        card.querySelector('.thumb').appendChild(cv);
        card.addEventListener('click', () => {
          this.game.build.selectFromCatalog(def.id);
          this.showInfo(def);
        });
        card.addEventListener('pointerenter', () => this.showInfo(def));
        card.addEventListener('pointerleave', () => this.showInfo(this.game.build.held ? this.game.build.held.def : null));
        grid.appendChild(card);
      });
      this.markSelected(this.game.build.held && !this.game.build.held.src ? this.game.build.held.def.id : null);
      $('cat-scroll').scrollTop = 0;
    },
    markSelected(id) {
      document.querySelectorAll('.cat-card').forEach((c) => c.classList.toggle('selected', c.dataset.id === id));
      if (id) this.showInfo(Cat.get(id));
    },
    showInfo(def) {
      const cv = $('cf-canvas');
      const g = cv.getContext('2d');
      g.clearRect(0, 0, cv.width, cv.height);
      if (!def) {
        $('cf-name').textContent = 'Select an item';
        $('cf-desc').textContent = 'Choose furniture to place it in your room.';
        return;
      }
      g.imageSmoothingEnabled = false;
      g.drawImage(this.thumb(def, 48), 0, 0);
      $('cf-name').textContent = def.name;
      const size = def.layer === 'wall' ? `${def.w} wall slot${def.w > 1 ? 's' : ''}` : `${def.w}×${def.h} tiles`;
      const rot = def.rot > 1 ? ' · Rotatable' : '';
      $('cf-desc').textContent = `${def.desc} (${size}${rot})`;
    },
  };

  HS.CatalogPanel = CatalogPanel;
})(window.HS);
