import assert from 'node:assert/strict'

export async function checkFumo(tab, engine) {
  const p = await tab({ hasTouch: true, viewport: { width: 390, height: 844 }, reducedMotion: 'reduce' })
  await p.goto('/fumo/')
  await p.tap('[data-filter=Wishlist]')
  await p.tap('.mast a[href="/projects/"]')
  await p.waitForSelector('[data-project]')
  await p.goBack()
  await p.waitForSelector('[data-filter=Wishlist][aria-pressed=true]')
  const items = p.locator('[data-fumo]:visible')
  assert.equal(await items.count(), 5)
  await items.first().tap()
  const title = p.locator('#fumo-name')
  const first = await title.innerText()
  await p
    .locator('.viewer')
    .evaluate((dialog) =>
      dialog.dispatchEvent(new KeyboardEvent('keydown', { key: 'ArrowRight', altKey: true })),
    )
  assert.equal(await title.innerText(), first, 'Leave browser navigation shortcuts alone')
  if (engine === 'chromium') {
    const session = await p.context().newCDPSession(p)
    const swipe = async (dx, dy, pinch = false) => {
      const box = await p.locator('.enlarged').boundingBox()
      const x = box.x + box.width / 2
      const y = box.y + box.height / 3
      for (let i = 0; i <= 8; i++) {
        const touchPoints = [{ id: 0, x: x + (dx * i) / 8, y: y + (dy * i) / 8 }]
        if (pinch) touchPoints.push({ id: 1, x: x + 24 - (dx * i) / 8, y: y + 32 })
        await session.send('Input.dispatchTouchEvent', {
          type: i === 0 ? 'touchStart' : 'touchMove',
          touchPoints,
        })
      }
      await session.send('Input.dispatchTouchEvent', { type: 'touchEnd', touchPoints: [] })
    }
    await swipe(-90, 2)
    assert.equal(await title.innerText(), await items.nth(1).getAttribute('data-fumo'))
    await swipe(90, 0)
    assert.equal(await title.innerText(), first)
    await swipe(60, 170)
    assert.equal(await title.innerText(), first, 'A vertical gesture must keep the same photo')
    await swipe(-90, 0, true)
    assert.equal(await title.innerText(), first, 'A pinch must keep the same photo')
    await session.detach()
  }
  await p.setViewportSize({ width: 640, height: 480 })
  assert.ok(await p.locator('.viewer').evaluate((e) => e.scrollHeight <= e.clientHeight + 1))
  await p.keyboard.press('Escape')
  await p.waitForFunction(() => document.activeElement?.matches('[data-fumo]'))
  await p.goForward()
  await p.waitForSelector('[data-project]')
  await p.tap('.mast a[href="/fumo/"]')
  await p.waitForSelector('[data-filter=All][aria-pressed=true]')
  assert.equal(await items.count(), 16, 'A new visit starts on the full shelf')
  await p.close()
}
