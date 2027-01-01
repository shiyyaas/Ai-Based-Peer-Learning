import { defineConfig, loadEnv } from 'vite'
import react from '@vitejs/plugin-react'
import tailwind from '@tailwindcss/vite'

export default defineConfig(({ mode }) => {
  const env = loadEnv(mode, '.', '')
  const backend = env.VITE_BACKEND_URL || 'http://127.0.0.1:8000'
  const proxy = { '/api': { target: backend, changeOrigin: true, ws: true } }
  return {
    plugins: [react(), tailwind()],
    css: { postcss: { plugins: [] } },
    server: { port: 5173, proxy },
    preview: { port: 4173, proxy },
  }
})
