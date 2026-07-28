/** Shared between the build-time render (music.astro frontmatter) and the
    client script, so both produce identical track markup. */

export type Song = {
	id: number
	title: string
	subtitle: string
	performer_title: string
	performers: string[]
	featured: string[]
	cover: string
	duration: number
	isClaimed: boolean
}

/** How many tracks are rendered per infinite-scroll step (and at build time). */
export const BATCH = 60

export function fmtDuration(d: number): string {
	const m = Math.floor(d / 60)
	const s = d % 60
	return `${m}:${String(s).padStart(2, '0')}`
}

/** Cover field is a comma-separated list of sizes; grab the small (160px) one. */
export function coverUrl(song: Song): string {
	if (!song.cover) return ''
	const parts = song.cover.split(',')
	return parts[parts.length - 1] ?? ''
}

export function accentHue(id: number): number {
	return id % 360
}
