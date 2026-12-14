/** Thin backlit rain for the near plane, kept out of video compression. */
import sharp from 'sharp'

const width = 768,
  height = 768
let seed = 5117
function random() {
  seed = (Math.imul(seed, 1664525) + 1013904223) >>> 0
  return seed / 4294967296
}

const rgba = Buffer.alloc(width * height * 4)
for (let drop = 0; drop < 192; drop++) {
  const x = Math.floor(random() * width)
  const y = Math.floor(random() * height)
  const opacity = 9 + random() ** 3 * 38
  const length = Math.floor(10 + random() * 27)
  for (let d = 0; d < length; d++) {
    const i = 4 * (((y + d) % height) * width + x)
    rgba[i] = 168
    rgba[i + 1] = 211
    rgba[i + 2] = 240
    rgba[i + 3] = Math.round(opacity * Math.sin((Math.PI * d) / length))
  }
}
await sharp(rgba, { raw: { width, height, channels: 4 } })
  .webp({ lossless: true })
  .toFile('public/city/showers.webp')
