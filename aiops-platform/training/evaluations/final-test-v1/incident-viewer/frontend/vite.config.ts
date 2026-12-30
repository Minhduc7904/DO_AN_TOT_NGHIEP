import react from '@vitejs/plugin-react';
import { defineConfig } from 'vite';

export default defineConfig({
  plugins: [react()],
  build: {
    outDir: '../incident_viewer/static',
    emptyOutDir: true,
    // Font để thành file riêng: CSP của API không cho font dạng `data:`.
    assetsInlineLimit: 0,
    // Giấy phép của React phải đi cùng bản build đã commit.
    license: { fileName: 'licenses.md' },
  },
  server: { host: '127.0.0.1', proxy: { '/api': 'http://127.0.0.1:8088' } },
});
