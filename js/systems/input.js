/*
 * Keyboard input. Tracks held direction keys in press order (the most recent
 * held key wins) and dispatches one-shot actions through a callback.
 */
(function (HS) {
  'use strict';
  const DIR_KEYS = {
    KeyW: 'up',
    ArrowUp: 'up',
    KeyS: 'down',
    ArrowDown: 'down',
    KeyA: 'left',
    ArrowLeft: 'left',
    KeyD: 'right',
    ArrowRight: 'right',
  };
  const ACTION_KEYS = {
    KeyR: 'rotate',
    Escape: 'escape',
    KeyY: 'settings',
    KeyB: 'build',
    KeyE: 'interact',
    Space: 'interact',
    Enter: 'interact',
    KeyL: 'lights',
    Delete: 'delete',
    Backspace: 'delete',
  };

  class Input {
    constructor(target) {
      this.held = []; // direction stack
      this.pressedThisFrame = new Set();
      this.onAction = null;
      this.enabled = true;
      target.addEventListener('keydown', (e) => this._down(e));
      target.addEventListener('keyup', (e) => this._up(e));
      window.addEventListener('blur', () => (this.held = []));
    }
    _isTyping(e) {
      const t = e.target;
      return t && (t.tagName === 'INPUT' || t.tagName === 'TEXTAREA' || t.isContentEditable) && t.type !== 'range' && t.type !== 'checkbox';
    }
    _down(e) {
      if (this._isTyping(e)) return;
      const dir = DIR_KEYS[e.code];
      if (dir) {
        e.preventDefault();
        // sliders capture arrow keys; give focus back to the game
        if (document.activeElement && document.activeElement.type === 'range') document.activeElement.blur();
        if (!this.held.includes(dir)) {
          this.held.push(dir);
          this.pressedThisFrame.add(dir);
        }
        return;
      }
      const act = ACTION_KEYS[e.code];
      if (act && !e.repeat) {
        if (act === 'interact' && document.activeElement && document.activeElement.tagName === 'BUTTON') {
          document.activeElement.blur();
        }
        if (e.code === 'Space' || e.code === 'Backspace') e.preventDefault();
        if (this.onAction) this.onAction(act, e);
      }
    }
    _up(e) {
      const dir = DIR_KEYS[e.code];
      if (!dir) return;
      // only release if no other key mapped to the same direction is held
      this.held = this.held.filter((d) => d !== dir);
    }
    heldDirection() {
      if (!this.enabled) return null;
      return this.held.length ? this.held[this.held.length - 1] : null;
    }
    justPressed(dir) {
      return this.pressedThisFrame.has(dir);
    }
    endFrame() {
      this.pressedThisFrame.clear();
    }
  }

  HS.Input = Input;
})(window.HS);
