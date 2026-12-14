import assert from 'node:assert/strict'
import sharp from 'sharp'

// Chromium assigns backdrop-filter to the whole named transition group.
// Checking just the disappearing text's opacity misses a lingering glass bar.
export async function checkHeaderReturn(page) {
  // Pin the city to the real opening frame while leaving transitions enabled.
  await page.addInitScript(() => {
    Object.defineProperty(navigator, 'connection', { value: { saveData: true } })
  })
  await page.goto('/projects/')
  await page.locator('.city img').evaluate((img) => img.decode())
  await page.evaluate(() => {
    scrollTo(0, document.documentElement.scrollHeight)
    document.addEventListener(
      'astro:before-swap',
      ({ viewTransition }) => {
        viewTransition.ready.then(() => {
          for (const animation of document.getAnimations()) {
            if (animation.timeline !== document.timeline) continue
            animation.pause()
            // The dimmer has finished at 320ms, the page dissolve runs for 330ms.
            animation.currentTime = 325
          }
          window.headerHeld = true
        })
      },
      { once: true },
    )
  })
  const home = page.locator('.return')
  await home.focus()
  await page.keyboard.press('Enter')
  await page.waitForFunction(() => window.headerHeld)
  // The navigation dissolve is nearly over, but the lettering is still
  // revealing. A clip on the SVG or heading would cut off the outer shadow.
  const layers = await page.locator('.identity h1').evaluate((heading) => {
    const wordmark = heading.querySelector('.name')
    return {
      heading: getComputedStyle(heading).clipPath,
      wordmark: getComputedStyle(wordmark).clipPath,
      revealing: getComputedStyle(wordmark.querySelector(':scope > use')).clipPath !== 'none',
      city: getComputedStyle(document.querySelector('.exposure')).filter,
    }
  })
  assert.deepEqual(layers, { heading: 'none', wordmark: 'none', revealing: true, city: 'none' })
  const skyline = async () => {
    const strip = await page.screenshot({ clip: { x: 0, y: 0, width: 1424, height: 80 } })
    return sharp(strip).removeAlpha().raw().toBuffer()
  }
  const during = await skyline()
  assert.ok(await page.evaluate(() => document.documentElement.hasAttribute('data-astro-transition')))
  await page.evaluate(() => {
    for (const animation of document.getAnimations()) {
      if (animation.playState === 'paused') animation.finish()
    }
  })
  await page.waitForFunction(() => !document.documentElement.hasAttribute('data-astro-transition'))
  const settled = await skyline()
  const changed = during.reduce((n, value, i) => n + (Math.abs(value - settled[i]) > 4), 0)
  assert.ok(changed < during.length * 0.002, 'header still blurs the skyline after fading')
}
