import assert from 'node:assert/strict'
import sharp from 'sharp'
import { preview } from 'astro'
import { chromium, firefox, webkit } from 'playwright'
import { access } from 'node:fs/promises'
import { checkHeaderReturn } from './header.mjs'
import { checkFumo } from './fumo.mjs'
import { checkRelease } from './release.mjs'

const engines = { chromium, firefox, webkit }
const engine = process.env.BROWSER || 'chromium'
assert(Object.hasOwn(engines, engine), 'Use chromium, firefox or webkit')
await access('dist/index.html')
// Playwright normally hides scrollbars in headless Chromium. A new scrollbar
// must be able to take space from the page during the interaction checks.
const browser = await engines[engine].launch(
  engine === 'chromium'
    ? {
        ignoreDefaultArgs: ['--hide-scrollbars'],
        args: ['--disable-features=OverlayScrollbar,OverlayScrollbars'],
      }
    : {},
)
const server = await preview({
  server: { host: '127.0.0.1', port: process.env.PORT ? Number(process.env.PORT) : 4666 },
  logLevel: 'error',
})
const baseURL = 'http://127.0.0.1:' + server.port
const failures = []
async function tab(options = {}) {
  const page = await browser.newPage({ baseURL, ...options })
  page.setDefaultTimeout(5000)
  page.on('pageerror', (err) => failures.push(err.message))
  page.on('response', (resp) => {
    if (resp.status() >= 400) failures.push(resp.url() + ' ' + resp.status())
  })
  return page
}
async function load(page, path) {
  console.log(engine, path)
  await page.goto(path)
  await page.evaluate(() => document.fonts.ready)
  const heading = await page.title()
  assert.doesNotMatch(heading, /Kirill/i)
  assert.equal(await page.locator('meta[property="og:title"]').getAttribute('content'), heading)
  assert.equal(await page.locator('link[rel="icon"]').getAttribute('href'), '/icon.png')
  if (path === '/') assert.equal(heading, 'Enkada — Software engineer')
}
async function checkSize(page, width, height, fit = false) {
  // Measure the settled page. Resizing during a native capture invalidates its geometry.
  await page.waitForFunction(() => !document.documentElement.hasAttribute('data-astro-transition'))
  await page.setViewportSize({ width, height })
  await page.evaluate(() => new Promise((r) => requestAnimationFrame(() => requestAnimationFrame(r))))
  const { w, h, client } = await page.evaluate(() => ({
    client: document.documentElement.clientWidth,
    w: document.documentElement.scrollWidth,
    h: document.documentElement.scrollHeight,
  }))
  const id = engine + ' ' + page.url() + ' ' + width + '×' + height
  if (w > client + 1) failures.push(id + ' overflow ' + w + ' vs client ' + client)
  if (fit && h > height + 1) failures.push(id + ' scroll ' + h)
}
const monitors = [
  [1024, 600],
  [1024, 768],
  [1152, 648],
  [1280, 720],
  [1280, 1024],
  [1366, 768],
  [1440, 900],
  [1600, 670],
  [1920, 1080],
  [2560, 1325],
  [2560, 1440],
  [3440, 1440],
  [3840, 2160],
]
const portable = [
  [320, 568],
  [360, 800],
  [390, 844],
  [430, 932],
  [820, 1180],
  [768, 1024],
  [640, 360],
  [844, 390],
]
async function sweep(page, desktop = false) {
  for (const [w, h] of desktop
    ? monitors
    : [
        [1440, 900],
        [1024, 768],
      ])
    await checkSize(page, w, h, desktop)
  for (const [w, h] of portable) await checkSize(page, w, h)
}
async function images(page) {
  await page.evaluate(() =>
    Promise.all(
      Array.from(document.images)
        .filter((img) => img.hasAttribute('src'))
        .map((img) => {
          img.loading = 'eager'
          return img.decode()
        }),
    ),
  )
}

async function checkMast(page) {
  const result = await page.evaluate(async () => {
    const position = scrollY
    scrollTo(0, document.documentElement.scrollHeight)
    await new Promise((resolve) => requestAnimationFrame(() => requestAnimationFrame(resolve)))
    const visible = (el) => {
      const { x, y, width, height } = el.getBoundingClientRect()
      return (
        y >= -1 &&
        y + height < innerHeight &&
        el.contains(document.elementFromPoint(x + width / 2, y + height / 2))
      )
    }
    const top = document.querySelector('.mast').getBoundingClientRect().top
    const controls = [...document.querySelectorAll('.mast a, [data-motion]:not([hidden])')]
    const pass = Math.abs(top) < 1 && controls.every(visible)
    scrollTo(0, position)
    return pass
  })
  assert.ok(result, 'navigation must stay usable after scrolling on ' + page.url())
}

async function checkStudy(page) {
  const slider = page.locator('city-study input')
  await slider.focus()
  await page.keyboard.press('End')
  assert.equal(await slider.inputValue(), '100')
  await page.keyboard.press('Home')
  assert.equal(await slider.inputValue(), '0')
  await slider.scrollIntoViewIfNeeded()
  const box = await slider.boundingBox()
  const y = box.y + box.height * 0.5
  await page.mouse.move(box.x + 12, y)
  await page.mouse.down()
  await page.mouse.move(box.x + box.width * 0.75, y, { steps: 6 })
  await page.mouse.up()
  assert.ok(Math.abs(Number(await slider.inputValue()) - 75) < 4)
  assert.equal(
    await page.locator('city-study').evaluate((el) => el.style.getPropertyValue('--divide')),
    (await slider.inputValue()) + '%',
  )
  assert.equal(await page.locator('dialog[open]').count(), 0)
}

async function checkPoster(page, noSource = false) {
  const poster = page.locator('.city img')
  assert.ok(await poster.isVisible())
  assert.ok(await poster.evaluate((img) => img.complete && img.naturalWidth > 0))
  assert.ok(await poster.evaluate((img) => Number(getComputedStyle(img).opacity) > 0))
  if (!noSource)
    await page.waitForFunction(() => getComputedStyle(document.querySelector('video')).opacity === '0')
  assert.equal(await page.locator('video').evaluate((v) => getComputedStyle(v).opacity), '0')
  assert.ok(await page.locator('video').evaluate((v) => v.paused))
  if (noSource) {
    assert.equal(await page.locator('video[src], video source[src]').count(), 0)
    assert.equal(await page.locator('video').evaluate((v) => v.currentSrc), '')
  }
}

async function homeFrames(page) {
  return page.evaluate(() => {
    const root = document.documentElement
    const elements = document.querySelectorAll(
      'h1, .facts, .note, .socials, .chapters, .chapters strong, .chapters small, a[href], button, .city, .city img, video',
    )
    const measure = () => {
      const positions = {}
      elements.forEach((element, index) => {
        const { x, y, width, height } = element.getBoundingClientRect()
        positions[index + ' ' + (element.href || element.localName)] = [x, y, width, height]
      })
      return {
        viewport: [innerWidth, innerHeight, root.clientWidth, root.clientHeight],
        scroll: [root.scrollWidth, root.scrollHeight, scrollX, scrollY],
        positions,
      }
    }
    const frames = [measure()]
    // Seek the real transitions (including pseudo-elements) instead of sleeping
    // through every hover. Reading the dimensions forces layout at each point.
    const animations = document
      .getAnimations()
      .filter((a) => a.playState === 'running' && Number.isFinite(a.effect.getComputedTiming().endTime))
    if (animations.length) {
      for (const fraction of [0.25, 0.5, 0.75]) {
        for (const a of animations) a.currentTime = a.effect.getComputedTiming().endTime * fraction
        frames.push(measure())
      }
      for (const a of animations) a.finish()
      frames.push(measure())
    }
    return frames
  })
}

async function checkHomeInteractions(page) {
  const controls = page.locator('a[href]:visible, button:visible')
  const count = await controls.count()
  assert.ok(count >= 7, 'missing home links')
  for (const [width, height] of monitors) {
    await checkSize(page, width, height, true)
    await page.locator('h1').click()
    const id = engine + ' home ' + width + '×' + height
    const baseline = (await homeFrames(page)).at(-1)
    assert.deepEqual(baseline.viewport, [width, height, width, height], id)
    assert.deepEqual(baseline.scroll, [width, height, 0, 0], id)
    const column = await page.evaluate(() => {
      const bounds = (selector) => document.querySelector(selector).getBoundingClientRect()
      const name = bounds('.name')
      const note = document.querySelector('.note')
      return {
        aligned: ['.note', '.socials', '.chapters'].every((selector) => {
          const row = bounds(selector)
          return Math.abs(row.left - name.left) < 1 && Math.abs(row.right - name.right) < 1
        }),
        lines: Math.round(bounds('.note').height / parseFloat(getComputedStyle(note).lineHeight)),
      }
    })
    assert.deepEqual(column, { aligned: true, lines: 2 }, id + ' wordmark, bio and navigation')
    const targets = await controls.evaluateAll((items) =>
      items.map((item) => {
        const r = item.getBoundingClientRect()
        return { x: r.x + r.width / 2, y: r.y + r.height / 2, label: item.href || item.ariaLabel }
      }),
    )
    assert.equal(targets.length, count, id + ' missing controls')
    async function stable(action) {
      for (const frame of await homeFrames(page)) assert.deepEqual(frame, baseline, id + ' ' + action)
    }
    for (const [i, { x, y, label }] of targets.entries()) {
      await page.mouse.move(x, y)
      assert.ok(await controls.nth(i).evaluate((el) => el.matches(':hover')), id + ' ' + label)
      await stable('hover ' + label)
      await page.mouse.move(1, 1)
      await stable('leave ' + label)
    }
    // Windows WebKit only tabs to form controls. Exercise link focus in keyboard modality there.
    if (engine === 'webkit') await page.keyboard.press('Tab')
    for (const [i, { label }] of targets.entries()) {
      if (engine === 'webkit') await controls.nth(i).focus()
      else if (i === 0 && (await page.locator('[data-motion]').isVisible())) {
        // The animation toggle precedes the headline that we clicked above.
        await page.keyboard.press('Shift+Tab')
      } else await page.keyboard.press('Tab')
      assert.ok(
        await controls.nth(i).evaluate((el) => el.matches(':focus-visible')),
        id +
          ' tab target ' +
          label +
          ' instead of ' +
          (await page.evaluate(() => document.activeElement?.outerHTML.slice(0, 100))),
      )
      // Each Tab also checks the previous control's loss of focus.
      await stable('keyboard focus ' + label)
    }
    await page.locator('h1').click()
    await stable('blur')
  }
}

try {
  if (engine === 'chromium') {
    const header = await tab({ reducedMotion: 'no-preference', viewport: { width: 1424, height: 960 } })
    await checkHeaderReturn(header)
    await header.close()
  }
  const p = await tab({ reducedMotion: 'reduce' })
  await p.clock.setFixedTime(new Date('2027-02-16T20:59:59Z'))
  await load(p, '/')
  await images(p)
  assert.equal(await p.locator('[data-age]').innerText(), '23')
  await p.clock.setFixedTime(new Date('2027-02-16T21:00:00Z'))
  await p.evaluate(() => document.dispatchEvent(new Event('visibilitychange')))
  assert.equal(await p.locator('[data-age]').innerText(), '24')
  assert.equal(await p.locator('.socials a').count(), 4)
  assert.equal(await p.locator('a[href="/"],audio').count(), 0)
  assert.equal(await p.locator('video').count(), 1)
  assert.equal(await p.locator('video[muted][playsinline][loop][preload="none"]').count(), 1)
  assert.equal(await p.locator('button[data-motion]').count(), 1)
  await checkPoster(p, true)
  assert.deepEqual(
    (await p.locator('.chapters a strong').allTextContents()).map((s) => s.trim()),
    ['Projects', 'Uses', 'Fumos'],
  )
  assert.deepEqual(await p.locator('.note strong').allTextContents(), ['Kirill', 'Codex'])
  assert.equal(await p.evaluate(() => document.getAnimations().length), 0)
  await sweep(p, true)
  await checkSize(p, 1366, 768)
  const stage = await p.locator('.city').elementHandle()
  const cityFilter = () => p.locator('.exposure').evaluate((el) => getComputedStyle(el).filter)
  assert.equal(await cityFilter(), 'none')
  const framing = await p.locator('.exposure').boundingBox()
  await p.locator('.chapters a[href="/uses/"]').click()
  await p.waitForSelector('dt')
  await p.waitForFunction(() => !document.documentElement.hasAttribute('data-astro-transition'))
  assert.ok(await stage.evaluate((node) => node === document.querySelector('.city')))
  const nextFraming = await p.locator('.exposure').boundingBox()
  assert.equal(await cityFilter(), 'blur(4px)')
  for (const k of ['x', 'y', 'width', 'height'])
    assert.ok(Math.abs(nextFraming[k] - framing[k]) < 1, 'city ' + k + ' changed')
  await checkPoster(p, true)
  // Contrast tools cannot see text behind a translucent, pointer-transparent
  // layer. Check the actual reduced-motion rendering for bright letterforms.
  const title = await p.locator('h1').screenshot()
  const pixels = await sharp(title).greyscale().raw().toBuffer()
  assert.ok(pixels.filter((luma) => luma > 225).length > 100, 'Uses heading under city dimmer')
  assert.equal(await p.locator('dt').count(), 24)
  assert.equal(await p.locator('dt svg path[d]').count(), 24)
  await p.evaluate(() => document.fonts.ready)
  await sweep(p, true)
  await checkSize(p, 1440, 900)
  await p.locator('.mast a[href="/fumo/"]').click()
  await p.waitForSelector('.filters')
  await images(p)
  assert.equal(await cityFilter(), 'blur(4px)')
  await sweep(p)
  await checkSize(p, 1440, 900)
  const count = async (n) => assert.equal(await p.locator('.shelf li:visible').count(), n)
  await count(16)
  assert.equal(await p.locator('.shelf a[href$=".png"]').count(), 16)
  assert.equal(await p.locator('.shelf .badge:visible').count(), 16)
  // A decorative glow on the right-hand photo once caused a horizontal scrollbar.
  for (const [width, height] of [
    [320, 568],
    [390, 844],
    [576, 800],
    [1024, 768],
    [1440, 900],
  ]) {
    await checkSize(p, width, height)
    const last = p.locator('.shelf a').last()
    await last.hover()
    const { scrollWidth, clientWidth } = await p.evaluate(() => ({
      scrollWidth: document.documentElement.scrollWidth,
      clientWidth: document.documentElement.clientWidth,
    }))
    assert.ok(scrollWidth <= clientWidth, engine + ' plush hover overflow ' + width)
  }
  await p.evaluate(() => window.scrollTo(0, 0))
  await p.click('[data-filter=Owned]')
  await count(11)
  await p.click('[data-filter=Wishlist]')
  await count(5)
  await p.locator('.shelf li:visible a').first().click()
  const name = p.locator('#fumo-name')
  const first = await name.innerText()
  assert.equal((await p.locator('.viewer .badge').innerText()).trim(), 'Wishlist')
  await p.keyboard.press('ArrowRight')
  assert.notEqual(await name.innerText(), first)
  await p.keyboard.press('ArrowLeft')
  assert.equal(await name.innerText(), first)
  // Test copy without touching the system clipboard.
  await p.evaluate(
    () =>
      Object.defineProperty(navigator, 'clipboard', {
        value: {
          writeText: async (v) => {
            window.copied = v
          },
        },
      }) && null,
  )
  await p.click('.copy')
  assert.equal(await p.evaluate(() => window.copied), first)
  await p.keyboard.press('Escape')
  await p.click('[data-filter=All]')
  await count(16)
  await p.click('.mast a[href="/projects/"]')
  await p.waitForSelector('[data-project]')
  await images(p)
  const projects = await p.locator('[data-project]').evaluateAll((links) => links.map((a) => a.pathname))
  assert.equal(projects.length, 7)
  assert.equal(await p.locator('[data-project] img[src^="/exhibits/"]').count(), 7)
  assert.equal(projects[0], '/projects/last-train/')
  assert.equal(await p.locator('[data-project] .models').count(), 3)
  await checkMast(p)
  assert.equal(await p.locator('img[src^="/screens/"]').count(), 0)
  assert.ok(await p.evaluate(() => document.documentElement.scrollHeight > innerHeight))
  await sweep(p)
  let screenshots = new Set()
  for (const path of projects) {
    await load(p, path)
    await images(p)
    assert.equal(await p.locator('h1').count(), 1)
    assert.equal(
      await p.locator('article .studio img').getAttribute('src'),
      '/exhibits/' + path.split('/')[2] + '.webp',
    )
    await sweep(p)
    await checkSize(p, 1440, 900)
    await checkMast(p)
    if (path === '/projects/last-train/') {
      assert.equal(await p.locator('time').getAttribute('datetime'), '2026-12-13')
      assert.match(await p.locator('.credit').textContent(), /Codex.*6\.3 Astra/)
      await checkStudy(p)
    }
    if (path === '/projects/enkada-dev/') {
      assert.equal(await p.locator('time').textContent(), '2025')
      assert.match(await p.locator('.credit').textContent(), /Claude Fable 5.*Claude Opus 5/)
      assert.equal(await p.locator('.pair [data-screen]').count(), 2)
    }
    if (path === '/projects/tg-ai-userbot/') {
      assert.match(
        await p.locator('.credit').textContent(),
        /Claude Opus 4\.8.*Claude Fable 5.*Claude Opus 5/,
      )
    }
    const shots = p.locator('[data-screen]')
    const files = await shots.evaluateAll((a) => a.map((x) => x.pathname))
    if (files.length) {
      files.forEach((src) => screenshots.add(src))
      // The phone original is never needed until it is opened. Hold its
      // request to ensure the caption never appears above the previous image.
      const delayPhone = path === '/projects/last-train/'
      let release
      if (delayPhone) {
        const held = new Promise((resolve) => (release = resolve))
        await p.route(
          files.at(-1),
          async (route) => {
            await held
            await route.continue()
          },
          { times: 1 },
        )
      }
      await shots.first().click()
      await p.waitForSelector('[data-project-viewer][open]')
      for (const [selector, side] of [
        ['[data-prev]', 0],
        ['[data-next]', 1],
      ]) {
        const bounds = await p.locator(selector).boundingBox()
        assert.ok(Math.abs(bounds.y + bounds.height / 2 - 450) < 16)
        assert.ok(Math.abs(bounds.x + bounds.width / 2 - side * 1440) < 115)
      }
      await p.keyboard.press('ArrowLeft')
      const img = p.locator('.canvas img')
      assert.equal(await img.evaluate((img) => new URL(img.src).pathname), files.at(-1))
      if (delayPhone) {
        try {
          const loading = await p.locator('.canvas').evaluate((el) => ({
            background: getComputedStyle(el).backgroundImage,
            opacity: getComputedStyle(el.querySelector('img')).opacity,
          }))
          assert.match(loading.background, /shot-last-train-3\.webp/)
          assert.equal(loading.opacity, '0')
        } finally {
          release()
        }
        await p.waitForSelector('.canvas:not([aria-busy])')
        await img.evaluate((i) => i.decode())
        assert.equal(await img.evaluate((i) => getComputedStyle(i).opacity), '1')
      }
      await p.keyboard.press('ArrowRight')
      assert.equal(await img.evaluate((img) => new URL(img.src).pathname), files[0])
      await img.evaluate((img) => img.decode())
      await p.click('[data-zoom]')
      await p.waitForSelector('[data-project-viewer].zoomed')
      await p.click('[data-close]')
      await p.waitForFunction(() => document.activeElement === document.querySelector('[data-screen]'))
    }
  }
  assert.equal([...screenshots].filter((s) => s.startsWith('/screens/')).length, 28)
  assert.equal(screenshots.size, 34)
  await p.close()
  await checkFumo(tab, engine)
  const mobile = await tab({
    hasTouch: true,
    viewport: { width: 390, height: 844 },
    reducedMotion: 'reduce',
  })
  await load(mobile, '/')
  const phoneCity = mobile.locator('.exposure')
  const phoneFrame = await phoneCity.boundingBox()
  await mobile.tap('.chapters a[href="/fumo/"]')
  await mobile.waitForSelector('.filters')
  const phoneBackground = await phoneCity.boundingBox()
  for (const k of ['x', 'y', 'width', 'height'])
    assert.ok(Math.abs(phoneBackground[k] - phoneFrame[k]) < 1, 'phone city ' + k + ' changed')
  await mobile.tap('[data-filter="Owned"]')
  await mobile.locator('[data-fumo]:visible').first().tap()
  await mobile.tap('.viewer .next')
  for (const [width, height] of [
    [844, 390],
    [568, 320],
    [390, 844],
  ]) {
    await checkSize(mobile, width, height)
    assert.ok(
      await mobile.locator('.viewer').evaluate((e) => e.scrollHeight <= e.clientHeight + 1),
      'plush dialog scroll at ' + width,
    )
  }
  await mobile.tap('.dismiss')
  await mobile.tap('.return')
  await mobile.tap('.chapters a[href="/projects/"]')
  await mobile.tap('[data-project][href*="hedgehog"]')
  await mobile.tap('[data-screen]')
  await mobile.tap('[data-next]')
  assert.equal(await mobile.locator('dialog output').textContent(), '2 / 8')
  await mobile.tap('[data-close]')
  if (engine === 'chromium') {
    // A native range can jump to the touch point when scrolling starts.
    // Send a real gesture through the browser's touchscreen input path.
    await load(mobile, '/projects/last-train/')
    const slider = mobile.locator('city-study[ready] input')
    await slider.evaluate((node) => node.scrollIntoView({ block: 'center' }))
    const { x, y, width, height } = await slider.boundingBox()
    const session = await mobile.context().newCDPSession(mobile)
    const drag = async (start, dx, dy) => {
      for (let i = 0; i <= 12; i++) {
        await session.send('Input.dispatchTouchEvent', {
          type: i === 0 ? 'touchStart' : 'touchMove',
          touchPoints: [{ x: x + start * width + (dx * i) / 12, y: y + height / 2 + (dy * i) / 12 }],
        })
      }
      await session.send('Input.dispatchTouchEvent', { type: 'touchEnd', touchPoints: [] })
    }
    await drag(0.44, width * 0.4, 3)
    const value = await slider.inputValue()
    assert.ok(Math.abs(Number(value) - 84) < 3)
    const position = await mobile.evaluate(() => scrollY)
    await drag(0.25, 3, 125)
    await mobile.waitForFunction((y) => scrollY < y - 25, position)
    assert.equal(await slider.inputValue(), value, 'scrolling should leave the comparison unchanged')
    await session.detach()
  }
  await mobile.close()
  for (const connection of [{ saveData: true }, { effectiveType: '2g' }]) {
    const limited = await tab({ reducedMotion: 'no-preference', viewport: { width: 390, height: 844 } })
    await limited.addInitScript(
      (value) => Object.defineProperty(navigator, 'connection', { value }),
      connection,
    )
    await load(limited, '/')
    await limited.locator('picture img').evaluate((img) => img.decode())
    await limited.evaluate(
      () => new Promise((resolve) => requestAnimationFrame(() => requestAnimationFrame(resolve))),
    )
    await checkPoster(limited, true)
    await limited.close()
  }
  const motion = await tab({ reducedMotion: 'no-preference', viewport: { width: 1440, height: 900 } })
  await load(motion, '/')
  const film = motion.locator('video')
  const playable = await film.evaluate(
    (v) =>
      !!(v.canPlayType('video/webm; codecs="vp9"') || v.canPlayType('video/mp4; codecs="avc1.42E01E"')),
  )
  const play = motion.getByRole('button', { name: 'Play animation', exact: true })
  const pause = motion.getByRole('button', { name: 'Pause animation', exact: true })
  if (playable) {
    await motion.waitForFunction(() => {
      const v = document.querySelector('video')
      return v.currentSrc && v.currentTime > 0 && !v.paused && Number(getComputedStyle(v).opacity) > 0
    })
    assert.ok(await film.evaluate((v) => v.muted && v.loop && v.hasAttribute('playsinline')))
    await pause.click()
    await play.waitFor()
    await motion.emulateMedia({ reducedMotion: 'reduce' })
    await motion.emulateMedia({ reducedMotion: 'no-preference' })
    await motion.evaluate(
      () => new Promise((r) => requestAnimationFrame(() => requestAnimationFrame(r))),
    )
    assert.ok(await film.evaluate((v) => v.paused))
  } else {
    await checkPoster(motion)
    assert.ok(await motion.locator('[data-motion]').isHidden())
  }
  await checkHomeInteractions(motion)
  // The largest monitor fits almost all exhibits. Use a viewport where
  // Back must restore a substantial scroll offset as well as keyboard focus.
  await checkSize(motion, 1440, 900, true)
  if (await motion.evaluate(() => matchMedia('(any-hover:hover)').matches)) {
    const card = motion.locator('.chapters a').first()
    const box = await card.boundingBox()
    await motion.mouse.move(box.x + 6, box.y + box.height / 2)
    const x = () => card.evaluate((e) => parseFloat(e.style.getPropertyValue('--x')))
    const left = await x()
    await motion.mouse.move(box.x + box.width - 6, box.y + box.height / 2)
    assert.ok((await x()) - left > 55, 'home light follows pointer')
  }
  if (playable) {
    await play.focus()
    await motion.keyboard.press('Space')
    await pause.waitFor()
    assert.ok(await film.evaluate((v) => !v.paused))
  }
  await motion.locator('.chapters a').first().click()
  await motion.waitForSelector('[data-project]')
  await motion.waitForFunction(() => !document.documentElement.hasAttribute('data-astro-transition'))
  const lastProject = motion.locator('[data-project]').last()
  await lastProject.scrollIntoViewIfNeeded()
  await lastProject.focus()
  await motion.waitForFunction(() => scrollY > 250)
  const beforeArticle = await motion.evaluate(() => scrollY)
  assert.ok(beforeArticle > 250)
  await motion.keyboard.press('Enter')
  await motion.waitForSelector('[data-screen]')
  await motion.waitForFunction(() => !document.documentElement.hasAttribute('data-astro-transition'))
  const nextProject = motion.locator('main > a.next')
  await nextProject.scrollIntoViewIfNeeded()
  await nextProject.focus()
  const bottom = await motion.evaluate(() => scrollY)
  await motion.keyboard.press('Enter')
  await motion.waitForSelector('city-study[ready]')
  await motion.waitForFunction(() => !document.documentElement.hasAttribute('data-astro-transition'))
  await motion.goBack()
  await motion.waitForSelector('.lead')
  await motion.waitForFunction(() => !document.documentElement.hasAttribute('data-astro-transition'))
  assert.ok(await nextProject.evaluate((a) => a === document.activeElement))
  assert.ok(Math.abs((await motion.evaluate(() => scrollY)) - bottom) < 2)
  await motion.goBack()
  await motion.waitForSelector('[data-project]')
  await motion.waitForFunction(() => !document.documentElement.hasAttribute('data-astro-transition'))
  assert.ok(
    await motion
      .locator('[data-project]')
      .last()
      .evaluate((node) => document.activeElement === node),
  )
  assert.ok(Math.abs((await motion.evaluate(() => scrollY)) - beforeArticle) < 2)
  await motion.close()
  if (playable) {
    const failed = await tab({ reducedMotion: 'no-preference' })
    // Use real media decoding errors, including browsers whose native player bypasses request routing.
    await failed.addInitScript(() => {
      document.addEventListener(
        'error',
        (event) => {
          if (event.target instanceof HTMLVideoElement) window.mediaFailed = true
        },
        true,
      )
    })
    await load(failed, '/')
    await failed.locator('video').evaluate((v) => {
      v.src = 'data:video/mp4;base64,YnJva2Vu'
      v.load()
    })
    await failed.waitForFunction(() => window.mediaFailed)
    await checkPoster(failed)
    assert.ok(await failed.locator('[data-motion]').isHidden())
    await failed.close()
  }
  const plain = await tab({ javaScriptEnabled: false })
  console.log(engine, 'no-script fallback')
  await plain.goto('/')
  await checkPoster(plain, true)
  assert.ok(await plain.locator('[data-motion]').isHidden())
  await plain.click('.chapters a[href="/projects/"]')
  await plain.click('[data-project][href*="attendance"]')
  await plain.waitForSelector('a[data-screen]')
  assert.equal(await plain.locator('[data-screen]').count(), 8)
  await plain.goto('/projects/last-train/')
  assert.equal(await plain.locator('a[data-screen]').count(), 4)
  assert.ok(await plain.locator('city-study input').isHidden())
  await plain.click('a[href="/projects/enkada-dev/"]')
  assert.equal(await plain.locator('a[data-screen]').count(), 2)
  await plain.goto('/fumo/')
  assert.equal(await plain.locator('.shelf .badge:visible').count(), 16)
  assert.equal(await plain.locator('.filters').isHidden(), true)
  await plain.close()
  await checkRelease(browser, baseURL)
  assert.deepEqual(failures, [])
  console.log(
    engine +
      ' passed layout, age, navigation, motion, galleries, keyboard, touch, no-script and release checks.',
  )
} finally {
  await browser.close()
  await server.stop()
}
