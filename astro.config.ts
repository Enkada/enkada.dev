import { defineConfig } from 'astro/config'

export default defineConfig({
	site: 'https://projects.enkada.dev',
	base: '/enkada-dev',
	trailingSlash: 'never',
	server: { host: '127.0.0.1' },
})
