import vue from '@vitejs/plugin-vue'
import { defineConfig } from 'vitest/config'
import { viteSingleFile } from 'vite-plugin-singlefile'

export default defineConfig({
  base: './',
  plugins: [vue(), viteSingleFile()],
  test: { pool: 'vmThreads', exclude: ['e2e/**', 'node_modules/**', 'dist/**'] },
})
