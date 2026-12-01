/// <reference types="vitest" />
import react from '@vitejs/plugin-react'
import { defineConfig } from 'vite'

export default defineConfig({
  plugins: [react()],
  server: { proxy: { '/api': 'http://localhost:8000', '/health': 'http://localhost:8000' } },
  build: { rollupOptions: { output: { manualChunks: { charts: ['recharts'], firebase: ['firebase/app', 'firebase/auth'] } } } },
  test: { globals: true, environment: 'jsdom', setupFiles: ['./tests/setup.ts'], include: ['tests/**/*.test.tsx'], coverage: { reporter: ['text'] } },
})
