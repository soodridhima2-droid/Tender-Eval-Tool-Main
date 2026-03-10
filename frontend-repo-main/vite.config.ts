// vite.config.ts
import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'

export default defineConfig({
  plugins: [react()],
  server: {
    proxy: {
      // All requests starting with /api/ will be forwarded to backend
      '/api': {
        target: 'http://127.0.0.1:8000',  // Your backend port
        changeOrigin: true,               // Important for host header
        rewrite: (path) => path.replace(/^\/api/, ''),  // Remove /api prefix
        secure: false,                    // For local HTTP
      },
    },
  },
})