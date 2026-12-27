import { defineConfig } from 'vite'
import vue from '@vitejs/plugin-vue'
import path from 'path'

const API_TARGET = process.env.VITE_API_URL || 'http://localhost:8080'

// https://vitejs.dev/config/
export default defineConfig({
  plugins: [vue()],
  resolve: {
    alias: {
      '@': path.resolve(__dirname, './src'),
    },
  },
  server: {
    port: 5173,
    proxy: {
      '/albums': {
        target: API_TARGET,
        changeOrigin: true,
      },
      '/scrape': {
        target: API_TARGET,
        changeOrigin: true,
      },
      '/apple-music': {
        target: API_TARGET,
        changeOrigin: true,
      },
      '/api': {
        target: API_TARGET,
        changeOrigin: true
      }
    }
  }
}) 
