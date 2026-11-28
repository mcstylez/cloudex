import { defineConfig } from 'vite';

// Static build for Cloudflare Pages: `npm run build` → ./dist
export default defineConfig({
  base: './',
  server: { port: 5173, open: false },
  preview: { port: 4173 },
  build: {
    outDir: 'dist',
    target: 'es2022',
    sourcemap: true,
    assetsInlineLimit: 0,
    chunkSizeWarningLimit: 1200,
    rollupOptions: {
      output: {
        // keep the PixiJS engine in its own long-cacheable chunk
        manualChunks(id: string) {
          if (id.includes('node_modules/pixi.js') || id.includes('node_modules/@pixi')) return 'pixi';
          return undefined;
        },
      },
    },
  },
});
