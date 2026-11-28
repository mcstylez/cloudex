export const clamp = (v: number, a: number, b: number): number => (v < a ? a : v > b ? b : v);
export const lerp = (a: number, b: number, t: number): number => a + (b - a) * t;

/** Unique id for furniture instances (a server may later replace these). */
export function uid(): string {
  if (typeof crypto !== 'undefined' && 'randomUUID' in crypto) return 'f_' + crypto.randomUUID().replace(/-/g, '').slice(0, 16);
  return 'f_' + Date.now().toString(36) + Math.random().toString(36).slice(2, 10);
}

export function byId<T extends HTMLElement = HTMLElement>(id: string): T {
  const el = document.getElementById(id);
  if (!el) throw new Error(`Missing #${id}`);
  return el as T;
}
