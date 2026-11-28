/**
 * Hearthwood Housing – entry point.
 */
import './styles/main.css';
import { TextureSource } from 'pixi.js';
import { Game } from './app/game';

// Pixel art: never blur textures unless a texture explicitly asks for it.
TextureSource.defaultOptions.scaleMode = 'nearest';

async function boot(): Promise<void> {
  const game = new Game();
  await game.start();
  if (import.meta.env.DEV) (window as unknown as { game: Game }).game = game;
  // also expose in production builds for automated smoke tests / debugging
  (window as unknown as { __hearthwood: Game }).__hearthwood = game;
}

boot().catch((err: unknown) => {
  console.error(err);
  const el = document.querySelector('#loading .loading-inner');
  if (el) el.textContent = 'Something went wrong: ' + (err instanceof Error ? err.message : String(err));
});
