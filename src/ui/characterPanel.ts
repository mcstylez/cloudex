/*
 * Character creator / appearance editor.
 *
 * Opens automatically for a brand-new player ("create" mode – must confirm),
 * and later from the HUD portrait button, the C key, a mirror or a wardrobe
 * ("edit" mode – can cancel). Edits a draft copy of the appearance and shows
 * it on a live, rotatable, animated preview.
 */
import { events } from '../core/events';
import { byId } from '../core/util';
import type { Facing } from '../core/types';
import { CharacterArt } from '../art/character/characterArt';
import {
  BEARDS,
  EYE_COLORS,
  HAIR_COLORS,
  HAIR_STYLES,
  OUTFITS,
  OUTFIT_PALETTES,
  RACES,
  RACE_PRESETS,
  SKIN_TONES,
  randomAppearance,
  sanitizeAppearance,
  type Appearance,
  type Option,
} from '../art/character/appearance';
import type { Game } from '../app/game';

const TURN: Facing[] = ['down', 'left', 'up', 'right'];
const NAMES = ['Aldric', 'Brynn', 'Corin', 'Dagny', 'Elowen', 'Fenwick', 'Gorrum', 'Hilde', 'Isolde', 'Jory', 'Kael', 'Lyra', 'Mordak', 'Nyx', 'Orla', 'Pell', 'Rurik', 'Sable', 'Thane', 'Wren'];

/** Head-and-shoulders portrait cropped from the front idle frame. */
export function portrait(a: Appearance, size: number): HTMLCanvasElement {
  const f = CharacterArt.frame(a, 'down', 'idle', 0);
  const c = document.createElement('canvas');
  c.width = c.height = size;
  const g = c.getContext('2d')!;
  g.imageSmoothingEnabled = false;
  const top = a.race === 'dwarf' ? 3 : 0;
  const s = Math.floor(size / 16);
  g.drawImage(f, 0, top, 16, 16, Math.floor((size - 16 * s) / 2), Math.floor((size - 16 * s) / 2) + s, 16 * s, 16 * s);
  return c;
}

export class CharacterPanel {
  open = false;
  mode: 'create' | 'edit' = 'edit';
  private draft: Appearance;
  private facing = 0;
  private walking = true;
  private raf = 0;
  private t0 = 0;

  constructor(private game: Game) {
    this.draft = { ...game.player.appearance };
    byId('char-close').addEventListener('click', () => this.cancel());
    byId('char-cancel').addEventListener('click', () => this.cancel());
    byId('char-confirm').addEventListener('click', () => this.confirm());
    byId('char-random').addEventListener('click', () => {
      this.draft = randomAppearance();
      if (this.mode === 'create') byId<HTMLInputElement>('char-name').value = NAMES[Math.floor(Math.random() * NAMES.length)];
      this.render();
    });
    byId('char-rot-l').addEventListener('click', () => this.turn(1));
    byId('char-rot-r').addEventListener('click', () => this.turn(-1));
    byId('char-walk').addEventListener('click', () => {
      this.walking = !this.walking;
      byId('char-walk').classList.toggle('active', this.walking);
      byId('char-walk').textContent = this.walking ? 'Walking' : 'Idle';
    });
    byId('char-stage').addEventListener('pointerdown', () => this.turn(-1));
    // typing a name must not walk the character or trigger hotkeys
    byId('char-name').addEventListener('keydown', (e) => {
      e.stopPropagation();
      if (e.key === 'Enter' || e.key === 'Escape') (e.target as HTMLInputElement).blur();
    });
    events.on('player:appearance', () => this.updateHudPortrait());
    this.updateHudPortrait();
  }

  setOpen(open: boolean, mode: 'create' | 'edit' = 'edit'): void {
    if (open === this.open) return;
    this.open = open;
    const el = byId('char-panel');
    el.classList.toggle('open', open);
    el.classList.toggle('create', mode === 'create');
    el.setAttribute('aria-hidden', String(!open));
    if (open) {
      this.mode = mode;
      this.draft = { ...this.game.player.appearance };
      byId('char-title').textContent = mode === 'create' ? 'Create Your Character' : 'Appearance';
      byId('char-confirm').textContent = mode === 'create' ? 'Begin your journey' : 'Save appearance';
      byId<HTMLInputElement>('char-name').value = this.game.player.name;
      this.render();
      this.t0 = performance.now();
      const loop = (now: number) => {
        this.drawPreview(now);
        this.raf = requestAnimationFrame(loop);
      };
      this.raf = requestAnimationFrame(loop);
      this.game.hud.showPrompt(null);
    } else {
      cancelAnimationFrame(this.raf);
      // hand keyboard focus back to the game
      if (document.activeElement instanceof HTMLElement && el.contains(document.activeElement)) document.activeElement.blur();
    }
  }

  /** Esc / close: only allowed when editing an existing character. */
  cancel(): void {
    if (this.mode === 'create') return;
    this.setOpen(false);
  }

  private confirm(): void {
    const name = byId<HTMLInputElement>('char-name').value.trim().replace(/\s+/g, ' ').slice(0, 16) || 'Wanderer';
    const p = this.game.player;
    p.appearance = sanitizeAppearance(this.draft);
    p.name = name;
    events.emit('player:appearance', { id: p.id, name, appearance: { ...p.appearance } });
    const wasCreate = this.mode === 'create';
    this.mode = 'edit';
    this.setOpen(false);
    events.emit('toast', { text: wasCreate ? `Welcome home, ${name}!` : 'Appearance updated' });
  }

  private turn(d: number): void {
    this.facing = (this.facing + d + 4) % 4;
  }

  private drawPreview(now: number): void {
    const cv = byId<HTMLCanvasElement>('char-canvas');
    const g = cv.getContext('2d')!;
    g.clearRect(0, 0, cv.width, cv.height);
    const t = (now - this.t0) / 1000;
    const frame = this.walking ? CharacterArt.frame(this.draft, TURN[this.facing], 'walk', Math.floor(t * 6)) : CharacterArt.frame(this.draft, TURN[this.facing], 'idle', Math.floor(t * 1.6));
    g.drawImage(frame, 0, 0);
  }

  private updateHudPortrait(): void {
    const box = byId('hud-portrait');
    box.innerHTML = '';
    box.appendChild(portrait(this.game.player.appearance, 32));
  }

  // ---------------------------------------------------------------- UI
  private set<K extends keyof Appearance>(k: K, v: Appearance[K]): void {
    this.draft = sanitizeAppearance({ ...this.draft, [k]: v });
    this.render();
  }

  private render(): void {
    const root = byId('char-options');
    root.innerHTML = '';
    const d = this.draft;

    // race cards
    const race = this.section(root, 'Race', RACES.find((r) => r.id === d.race)!.desc);
    const cards = document.createElement('div');
    cards.className = 'race-cards';
    for (const r of RACES) {
      const b = document.createElement('button');
      b.className = 'race-card' + (r.id === d.race ? ' selected' : '');
      b.setAttribute('aria-pressed', String(r.id === d.race));
      const look = sanitizeAppearance({ ...d, ...RACE_PRESETS[r.id], race: r.id, skin: r.id === d.race ? d.skin : (RACE_PRESETS[r.id].skin ?? 0) });
      b.appendChild(portrait(r.id === d.race ? d : look, 48));
      const n = document.createElement('span');
      n.textContent = r.name;
      b.appendChild(n);
      b.addEventListener('click', () => {
        if (r.id === d.race) return;
        this.draft = sanitizeAppearance({ ...d, ...RACE_PRESETS[r.id], race: r.id, skin: RACE_PRESETS[r.id].skin ?? 0 });
        this.render();
      });
      cards.appendChild(b);
    }
    race.appendChild(cards);

    this.swatches(this.section(root, 'Skin tone'), SKIN_TONES[d.race].map((c, i) => ({ c, name: `Tone ${i + 1}` })), d.skin, (i) => this.set('skin', i));
    const hair = this.section(root, 'Hair');
    this.stepper(hair, HAIR_STYLES, d.hair, (v) => this.set('hair', v));
    this.swatches(hair, HAIR_COLORS, d.hairColor, (i) => this.set('hairColor', i));
    this.stepper(this.section(root, 'Facial hair'), BEARDS, d.beard, (v) => this.set('beard', v));
    this.swatches(this.section(root, 'Eyes'), EYE_COLORS, d.eyes, (i) => this.set('eyes', i));
    const outfit = this.section(root, 'Starter outfit', OUTFITS.find((o) => o.id === d.outfit)!.desc);
    this.stepper(outfit, OUTFITS, d.outfit, (v) => this.set('outfit', v));
    this.swatches(
      outfit,
      OUTFIT_PALETTES[d.outfit].map((p) => ({ name: p.name, c: p.a, c2: p.f })),
      d.outfitColor,
      (i) => this.set('outfitColor', i),
    );
  }

  private section(root: HTMLElement, title: string, sub?: string): HTMLElement {
    const s = document.createElement('section');
    s.className = 'char-section';
    s.innerHTML = `<h3>${title}</h3>${sub ? `<p class="char-sub">${sub}</p>` : ''}`;
    root.appendChild(s);
    return s;
  }

  private stepper<T extends string>(parent: HTMLElement, list: Option<T>[], value: T, onChange: (v: T) => void): void {
    const i = Math.max(0, list.findIndex((o) => o.id === value));
    const row = document.createElement('div');
    row.className = 'stepper';
    const prev = document.createElement('button');
    prev.className = 'step-btn';
    prev.textContent = '‹';
    prev.setAttribute('aria-label', 'Previous');
    const next = document.createElement('button');
    next.className = 'step-btn';
    next.textContent = '›';
    next.setAttribute('aria-label', 'Next');
    const label = document.createElement('span');
    label.className = 'step-label';
    label.innerHTML = `${list[i].name}<small>${i + 1} / ${list.length}</small>`;
    prev.addEventListener('click', () => onChange(list[(i - 1 + list.length) % list.length].id));
    next.addEventListener('click', () => onChange(list[(i + 1) % list.length].id));
    row.append(prev, label, next);
    parent.appendChild(row);
  }

  private swatches(parent: HTMLElement, list: { name: string; c: string; c2?: string }[], value: number, onChange: (i: number) => void): void {
    const row = document.createElement('div');
    row.className = 'color-row';
    list.forEach((o, i) => {
      const b = document.createElement('button');
      b.className = 'color-dot' + (i === value ? ' selected' : '');
      b.style.background = o.c2 ? `linear-gradient(135deg, ${o.c} 0 60%, ${o.c2} 60% 100%)` : o.c;
      b.dataset.tip = o.name;
      b.setAttribute('aria-label', o.name);
      b.addEventListener('click', () => onChange(i));
      row.appendChild(b);
    });
    parent.appendChild(row);
  }
}
