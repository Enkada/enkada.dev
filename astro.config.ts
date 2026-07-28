import { defineConfig } from 'astro/config'
import sitemap from '@astrojs/sitemap'

export default defineConfig({
	site: 'https://enkada.dev',
	integrations: [
		sitemap({
			filter: (page) => !page.includes('/404'),
		}),
	],
	// Serve dev/preview on the IPv4 loopback — plain `localhost` can resolve to ::1
	server: {
		host: '127.0.0.1',
	},
	devToolbar: {
		enabled: false,
	},
})
