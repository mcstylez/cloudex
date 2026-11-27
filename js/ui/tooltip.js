/*
 * Tooltips for any element with data-tip (title), data-tip-sub (detail) and
 * data-key (keyboard shortcut).
 */
(function (HS) {
  'use strict';
  const el = () => document.getElementById('tooltip');
  let current = null,
    timer = null;

  function render(target) {
    const t = el();
    const key = target.dataset.key ? `<kbd>${target.dataset.key}</kbd>` : '';
    const sub = target.dataset.tipSub ? `<div class="tt-sub">${target.dataset.tipSub}</div>` : '';
    t.innerHTML = `<div class="tt-title">${target.dataset.tip}${key}</div>${sub}`;
    position(target);
    t.classList.add('show');
  }
  function position(target) {
    const t = el();
    const r = target.getBoundingClientRect();
    const tw = t.offsetWidth,
      th = t.offsetHeight;
    let x = r.left + r.width / 2 - tw / 2;
    let y = r.top - th - 10;
    if (y < 8) y = r.bottom + 10;
    x = Math.max(8, Math.min(window.innerWidth - tw - 8, x));
    y = Math.max(8, Math.min(window.innerHeight - th - 8, y));
    t.style.left = x + 'px';
    t.style.top = y + 'px';
  }
  function hide() {
    clearTimeout(timer);
    current = null;
    el().classList.remove('show');
  }

  HS.Tooltip = {
    init() {
      document.addEventListener('pointerover', (e) => {
        const target = e.target.closest && e.target.closest('[data-tip]');
        if (target === current) return;
        clearTimeout(timer);
        if (!target) return hide();
        current = target;
        timer = setTimeout(() => current === target && render(target), 280);
      });
      document.addEventListener('pointerdown', () => hide());
      window.addEventListener('blur', hide);
    },
    refresh() {
      if (current && el().classList.contains('show')) render(current);
    },
    hide,
  };
})(window.HS);
