import { defineConfig } from 'astro/config'
import sitemap from '@astrojs/sitemap'

export default defineConfig({
	site: 'https://enkada.dev',
	/* Canonical URLs carry no trailing slash: /fumo, not /fumo/. `build.format`
	   stays 'directory' — the on-disk layout is still fumo/index.html — and this
	   only changes the URL Astro reports for a page, which is what feeds the
	   <link rel="canonical"> in Base.astro and the sitemap. Serving the unslashed
	   form without a redirect is Apache's half of the deal; see public/.htaccess,
	   which has to defeat mod_dir's DirectorySlash to hold up its end. */
	trailingSlash: 'never',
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
