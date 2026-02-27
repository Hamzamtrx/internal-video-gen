import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'

export default defineConfig({
  plugins: [react()],
  server: {
    port: 5173,
    proxy: {
      '/api': {
        target: 'http://localhost:8000',
        changeOrigin: true,
        timeout: 600000,  // 10 minutes for kie.ai + HeyGen validation
      },
      '/output': {
        target: 'http://localhost:8000',
        changeOrigin: true,
      },
      '/avatars': {
        target: 'http://localhost:8000',
        changeOrigin: true,
      },
      '/clips': {
        target: 'http://localhost:8000',
        changeOrigin: true,
      },
      '/final': {
        target: 'http://localhost:8000',
        changeOrigin: true,
      },
    },
  },
})
