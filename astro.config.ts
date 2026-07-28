import { defineConfig } from 'astro/config'
import sitemap from '@astrojs/sitemap'

export default defineConfig({
	site: 'https://enkada.dev',
	integrations: [
		sitemap({
			filter: (page) => !page.includes('/404'),
		}),
	],
	// Bind to IPv4 loopback explicitly — `localhost` resolves to ::1 here,
	// which the VPN blocks.
	server: {
		host: '127.0.0.1',
	},
	devToolbar: {
		enabled: false,
	},
})
