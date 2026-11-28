import type { G } from './pixel';

/** Which face of an object the sprite shows: S = front, N = back, W = side (E is mirrored). */
export type View = 'S' | 'N' | 'W';
export interface ArtState {
  on: boolean;
  frame: number;
}
/** dark / mid / light / highlight ramp (+ optional outline) */
export interface Pal {
  o?: string;
  d: string;
  m: string;
  l: string;
  h: string;
}
/** Option bag passed from the catalogue to parameterised art functions. */
export interface ArtOpts {
  wood: Pal;
  quilt: Pal;
  fab: Pal;
  cushion: Pal;
  double: boolean;
  up: number;
  depth: number;
  seed: number;
  runner: Pal | null;
  shelf: boolean;
  border: string;
  trim: string;
  field: string;
  accent: string;
  fringe: string;
  pattern: 'medallion' | 'diamonds' | 'stripes';
}
export type ArtFn = (g: G, v: View, W: number, H: number, st: ArtState, o: ArtOpts) => void;
export const opts = (o: Partial<ArtOpts>): ArtOpts => o as ArtOpts;
