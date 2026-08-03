import { defineCollection, z } from 'astro:content'
import { glob } from 'astro/loaders'

/* Projects are markdown case studies split across two eras: `before` AI
   assistance existed, and `with` it. The article body is prose only —
   screenshots live in frontmatter so every page renders them the same way. */
const projects = defineCollection({
	loader: glob({ pattern: '*.md', base: './src/content/projects' }),
	schema: ({ image }) =>
		z.object({
			title: z.string(),
			/** One-line description used on cards and in meta tags */
			tagline: z.string(),
			era: z.enum(['before', 'with']),
			year: z.string(),
			/** Where it came from: college internship, diploma, personal, … */
			origin: z.string(),
			stack: z.array(z.string()),
			/** Agent models that wrote the code. Empty on everything predating them,
			    which is the point: the plaque shows the era split by itself */
			builtWith: z.array(z.string()).default([]),
			/** Whether the project is still being worked on, honestly */
			status: z.enum(['active', 'abandoned']),
			links: z
				.object({
					demo: z.string().url().optional(),
					repo: z.string().url().optional(),
					extra: z.array(z.object({ label: z.string(), url: z.string().url() })).optional(),
				})
				.default({}),
			cover: image().optional(),
			/** Covers are dimmed to sit on the dark theme; set for covers that are
			    already dark so they skip the dimming and stay legible */
			darkCover: z.boolean().default(false),
			screenshots: z.array(image()).default([]),
			/** Sort order inside its era section (chronological) */
			order: z.number(),
			/** Marked while the article text is still a stub awaiting a rewrite */
			draft: z.boolean().default(false),
		}),
})

export const collections = { projects }
