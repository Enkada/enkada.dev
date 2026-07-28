/** Shared between the build-time render (music.astro frontmatter) and the
    client script, so both produce identical track markup. */

export type Song = {
	id: number
	title: string
	subtitle?: string
	artist: string
	/** 160px cover URL; absent when VK has no artwork for the track. */
	cover?: string
	duration: number
}

/** How many tracks are rendered per infinite-scroll step (and at build time). */
export const BATCH = 60

/** Track numbers are zero-padded to this width; the pad renders dimmed. */
export const NUM_PAD = 4

/** "0001" -> ["000", "1"] so the leading zeros can be styled separately. */
export function splitTrackNum(index: number): [string, string] {
	const num = String(index + 1)
	return [String().padStart(Math.max(NUM_PAD - num.length, 0), '0'), num]
}

export function fmtDuration(d: number): string {
	const m = Math.floor(d / 60)
	const s = d % 60
	return `${m}:${String(s).padStart(2, '0')}`
}

export function accentHue(id: number): number {
	return id % 360
}
