import { defineConfig } from 'astro/config'
import sitemap from '@astrojs/sitemap'

export default defineConfig({
  site: 'https://enkada.dev',
  integrations: [sitemap()],
  devToolbar: { enabled: false },
})
