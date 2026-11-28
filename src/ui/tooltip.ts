/**
 * Tooltips for any element with data-tip (title), data-tip-sub (detail) and
 * data-key (keyboard shortcut).
 */
import { byId } from '../core/util';

let current: HTMLElement | null = null;
let timer: ReturnType<typeof setTimeout> | undefined;
const el = () => byId('tooltip');

function render(target: HTMLElement): void {
  const t = el();
  const key = target.dataset.key ? `<kbd>${target.dataset.key}</kbd>` : '';
  const sub = target.dataset.tipSub ? `<div class="tt-sub">${target.dataset.tipSub}</div>` : '';
  t.innerHTML = `<div class="tt-title">${target.dataset.tip ?? ''}${key}</div>${sub}`;
  const r = target.getBoundingClientRect();
  const tw = t.offsetWidth,
    th = t.offsetHeight;
  let x = r.left + r.width / 2 - tw / 2;
  let y = r.top - th - 10;
  if (y < 8) y = r.bottom + 10;
  t.style.left = Math.max(8, Math.min(window.innerWidth - tw - 8, x)) + 'px';
  t.style.top = Math.max(8, Math.min(window.innerHeight - th - 8, y)) + 'px';
  t.classList.add('show');
}

export const Tooltip = {
  init(): void {
    document.addEventListener('pointerover', (e) => {
      const target = (e.target as Element | null)?.closest<HTMLElement>('[data-tip]') ?? null;
      if (target === current) return;
      clearTimeout(timer);
      if (!target) return Tooltip.hide();
      current = target;
      timer = setTimeout(() => current === target && render(target), 280);
    });
    document.addEventListener('pointerdown', () => Tooltip.hide());
    window.addEventListener('blur', () => Tooltip.hide());
  },
  refresh(): void {
    if (current && el().classList.contains('show')) render(current);
  },
  hide(): void {
    clearTimeout(timer);
    current = null;
    el().classList.remove('show');
  },
};
