/**
 * Keyboard input. Tracks held direction keys in press order (the most
 * recently pressed held key wins) and dispatches one-shot actions.
 */
import type { Facing } from '../core/types';
import type { DirectionSource } from './player';

export type Action = 'rotate' | 'escape' | 'settings' | 'build' | 'interact' | 'lights' | 'delete' | 'character';

const DIR_KEYS: Record<string, Facing> = {
  KeyW: 'up',
  ArrowUp: 'up',
  KeyS: 'down',
  ArrowDown: 'down',
  KeyA: 'left',
  ArrowLeft: 'left',
  KeyD: 'right',
  ArrowRight: 'right',
};
const ACTION_KEYS: Record<string, Action> = {
  KeyR: 'rotate',
  Escape: 'escape',
  KeyY: 'settings',
  KeyB: 'build',
  KeyE: 'interact',
  Space: 'interact',
  Enter: 'interact',
  KeyL: 'lights',
  KeyC: 'character',
  Delete: 'delete',
  Backspace: 'delete',
};

export class Input implements DirectionSource {
  onAction: ((a: Action, e: KeyboardEvent) => void) | null = null;
  enabled = true;
  private held: Facing[] = [];
  private pressed = new Set<Facing>();

  constructor(target: Window = window) {
    target.addEventListener('keydown', (e) => this.down(e));
    target.addEventListener('keyup', (e) => this.up(e));
    target.addEventListener('blur', () => (this.held = []));
  }

  private isTyping(e: KeyboardEvent): boolean {
    const t = e.target as HTMLElement | null;
    if (!t) return false;
    if (t instanceof HTMLInputElement) return t.type !== 'range' && t.type !== 'checkbox';
    return t.tagName === 'TEXTAREA' || t.isContentEditable;
  }
  private down(e: KeyboardEvent): void {
    if (this.isTyping(e)) return;
    const dir = DIR_KEYS[e.code];
    if (dir) {
      e.preventDefault();
      const active = document.activeElement;
      if (active instanceof HTMLInputElement && active.type === 'range') active.blur();
      if (!this.held.includes(dir)) {
        this.held.push(dir);
        this.pressed.add(dir);
      }
      return;
    }
    const act = ACTION_KEYS[e.code];
    if (act && !e.repeat) {
      if (act === 'interact' && document.activeElement instanceof HTMLButtonElement) document.activeElement.blur();
      if (e.code === 'Space' || e.code === 'Backspace') e.preventDefault();
      this.onAction?.(act, e);
    }
  }
  private up(e: KeyboardEvent): void {
    const dir = DIR_KEYS[e.code];
    if (dir) this.held = this.held.filter((d) => d !== dir);
  }
  heldDirection(): Facing | null {
    if (!this.enabled || !this.held.length) return null;
    return this.held[this.held.length - 1];
  }
  justPressed(dir: Facing): boolean {
    return this.pressed.has(dir);
  }
  endFrame(): void {
    this.pressed.clear();
  }
}
