import type { APIRoute } from 'astro'
import sharp from 'sharp'
import { fumos } from '../../data/fumos'
import { projects } from '../../data/projects'

// Only these build-time paths can supply input. Originals stay available to
// the gallery, downloads and visitors without JavaScript.
export function getStaticPaths() {
  const thumb = (file: string, src: string, width: number) => ({
    params: { file },
    props: { src, width },
  })
  return [
    thumb('projects', '/objects/projects.webp', 320),
    thumb('uses', '/objects/uses.webp', 320),
    ...fumos.map(({ id }) => thumb('fumo-' + id, '/fumos/' + id + '.png', 384)),
    thumb('study-frame', '/city/canal.webp', 960),
    thumb('study-clay', '/archive/maquette.webp', 960),
    ...projects.flatMap(({ slug, screens = [] }) => [
      thumb('model-' + slug, '/exhibits/' + slug + '.webp', 768),
      ...screens.flatMap(({ src }, i) =>
        slug === 'last-train' || (i > 0 && screens.length > 2)
          ? [thumb(`shot-${slug}-${i}`, src, 384)]
          : [],
      ),
    ]),
  ]
}

export const GET: APIRoute<{ src: string; width: number }> = async ({ props: { src, width } }) => {
  const file = await sharp('public' + src)
    .resize({ width, withoutEnlargement: true })
    .webp({ quality: 87, effort: 5 })
    .toBuffer()
  return new Response(new Uint8Array(file), { headers: { 'Content-Type': 'image/webp' } })
}
