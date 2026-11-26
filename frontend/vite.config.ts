import { defineConfig } from 'vite';
import react from '@vitejs/plugin-react';
import tailwindcss from '@tailwindcss/vite';
import { fileURLToPath, URL } from 'node:url';

export default defineConfig({
  plugins: [react(), tailwindcss()],
  resolve: {
    alias: {
      '@': fileURLToPath(new URL('./src', import.meta.url)),
    },
  },
  server: {
    host: true,
    port: 5173,
    hmr: {
      protocol: 'ws',
      host: 'localhost',
      port: 5173,
    },
    proxy: {
      '/api': {
        target: 'http://127.0.0.1:8000',
        changeOrigin: true,
        rewrite: (p) => p.replace(/^\/api/, ''),   // ✅ This strips '/api' so FastAPI gets '/v1/...'
      },
      '/ws': {
        target: 'ws://127.0.0.1:8000',
        ws: true,
      },
    },
  },
});


// frontend/vite.config.ts
// export default defineConfig({
//   plugins: [react(), tailwindcss()],
//   // ... resolve
//   server: {
//     host: true,
//     port: 5173,
//     hmr: {
//       protocol: 'ws',
//       host: 'localhost',
//     },
//     proxy: {
//       '/api': {
//         target: 'http://127.0.0.1:8000',
//         changeOrigin: true,
//         rewrite: (p) => p.replace(/^\/api/, ''),
//       },
//       '/ws': {
//         target: 'ws://127.0.0.1:8000',
//         ws: true,
//       },
//     },
//   },
// });