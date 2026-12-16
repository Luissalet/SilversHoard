import { createHash } from 'node:crypto';
import { readFileSync } from 'node:fs';
import { defineConfig } from 'vite';
import react from '@vitejs/plugin-react';
import tailwindcss from '@tailwindcss/vite';
import { rtLitePlugin } from './engine/scripts/rt_lite.mjs';

// The supplied pictures are 6 MB of base64 in one JSON: the app asks its server for each one when it shows it (GET /api/sprites/supplied/<id>,
// kept by the browser), so the page starts without them. The pages for friends have no server and carry them inside.
function suppliedSpritesPlugin() {
  return {
    name: 'silver-supplied-sprites',
    enforce: 'pre',
    load(id) {
      const file = id.split('?')[0];
      if (!file.endsWith('/presets/supplied_sprites.json')) return null;
      const art = JSON.parse(readFileSync(file, 'utf-8'));
      for (const [key, sprite] of Object.entries(art.sprites)) {
        const mark = createHash('sha1').update(sprite.image).digest('hex').slice(0, 8);
        sprite.image = `/api/sprites/supplied/${encodeURIComponent(key)}?v=${mark}`;
      }
      return JSON.stringify(art);
    },
  };
}

// The app: client/index.html -> silvers_hoard/static (the playable page for friends is built by vite.play.config.js into static/play).
// rtLitePlugin: the real-time chunk gets @pkmn/sim without learnsets, legality tables and descriptions (engine/scripts/rt_lite.mjs).
export default defineConfig({
  root: 'client',
  plugins: [suppliedSpritesPlugin(), rtLitePlugin(), react(), tailwindcss()],
  build: {
    outDir: '../silvers_hoard/static',
    emptyOutDir: true,
    chunkSizeWarningLimit: 1500,
    rollupOptions: { input: 'client/index.html' },
  },
  server: {
    host: '127.0.0.1',
    port: Number(process.env.VITE_PORT || 5173),
    proxy: {
      '/api': `http://127.0.0.1:${process.env.SILVER_PORT || process.env.PORT || 5230}`,
    },
  },
});
