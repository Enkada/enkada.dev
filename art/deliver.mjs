/** Package the offline Blender film. Commands run from the project root. */
import { spawnSync } from 'node:child_process'
import { existsSync, copyFileSync } from 'node:fs'
import sharp from 'sharp'

const ffmpeg =
  process.env.FFMPEG || (existsSync('C:/ffmpeg/bin/ffmpeg.exe') ? 'C:/ffmpeg/bin/ffmpeg.exe' : 'ffmpeg')
const file = 'docs/bridge2/edit.mp4'
const output = 'public/city'
const selected = process.argv.slice(2)
const encode = (name, width, codec, quality) => {
  // At phone resolution each lid spans only a few pixels. A slower VP9
  // search keeps the two lash lines moving together during brief blinks.
  const phoneVP9 = name === 'phone' && codec === 'webm'
  const args =
    codec === 'mp4'
      ? ['-c:v', 'libx264', '-preset', 'slow', '-movflags', '+faststart']
      : [
          '-c:v',
          'libvpx-vp9',
          '-b:v',
          '0',
          '-row-mt',
          '1',
          '-tile-columns',
          '2',
          '-cpu-used',
          phoneVP9 ? '2' : '4',
        ]
  const destination = name + '.' + codec
  const temporary = 'docs/bridge2/' + destination
  const result = spawnSync(
    ffmpeg,
    [
      '-hide_banner',
      '-loglevel',
      'error',
      '-y',
      '-i',
      file,
      '-an',
      '-vf',
      'scale=' + width + ':-2:flags=lanczos',
      ...args,
      '-pix_fmt',
      'yuv420p',
      '-crf',
      String(quality),
      '-g',
      '240',
      '-threads',
      phoneVP9 ? '5' : '8',
      temporary,
    ],
    { stdio: 'inherit', windowsHide: true },
  )
  if (result.status !== 0) throw result.error || new Error('Encoding failed')
  copyFileSync(temporary, output + '/' + destination)
  console.log('Finished', name, codec)
}
if (!selected.length || selected.includes('images')) {
  const still = sharp(output + '/canal.webp')
  await still
    .clone()
    .resize(1152)
    .webp({ quality: 91 })
    .toFile(output + '/phone.webp')
  await sharp('docs/bridge2/portrait.png')
    .webp({ quality: 92 })
    .toFile(output + '/cafe.webp')
}
for (const [name, width, crf, vp] of [
  ['phone', 1152, 23, 32],
  ['canal', 2560, 22.5, 31],
]) {
  if (selected.length && !selected.includes(name)) continue
  encode(name, width, 'mp4', crf)
  encode(name, width, 'webm', vp)
}
