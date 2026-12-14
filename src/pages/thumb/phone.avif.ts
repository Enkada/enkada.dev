import sharp from 'sharp'

// Use the same opening frame and crop as the mobile WebP and video.
export async function GET() {
  const poster = await sharp('public/city/canal.webp')
    .resize(1152)
    .avif({ quality: 63, effort: 5 })
    .toBuffer()
  return new Response(new Uint8Array(poster), { headers: { 'Content-Type': 'image/avif' } })
}
