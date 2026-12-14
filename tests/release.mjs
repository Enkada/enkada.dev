import assert from 'node:assert/strict'
import { createHash } from 'node:crypto'
import { readdir, readFile } from 'node:fs/promises'
import { join, relative } from 'node:path'
import sharp from 'sharp'

const site = 'https://enkada.dev'

async function locations(page, file) {
  const xml = await readFile('dist' + file, 'utf8')
  const urls = await page.evaluate((source) => {
    const doc = new DOMParser().parseFromString(source, 'application/xml')
    return [...doc.querySelectorAll('loc')].map((node) => node.textContent)
  }, xml)
  assert.ok(urls.length, 'Empty or invalid ' + file)
  for (const url of urls) assert.equal(new URL(url).origin, site, url)
  return urls
}

async function checkCover(src) {
  const data = await readFile('dist' + new URL(src).pathname)
  const { format, width, height } = await sharp(data).metadata()
  assert.deepEqual([format, width, height], ['jpeg', 1200, 630], src)
  return createHash('sha256').update(data).digest('hex')
}

// Compare the crawl with both the built pages and the sitemap. A page missing
// from both navigation and the sitemap would otherwise escape the check.
export async function checkRelease(browser, baseURL) {
  const entries = await readdir('dist', { recursive: true, withFileTypes: true })
  const files = new Set(
    entries
      .filter((f) => f.isFile())
      .map((f) => '/' + relative('dist', join(f.parentPath, f.name)).replaceAll('\\', '/')),
  )
  const pages = [...files]
    .filter((f) => f.endsWith('/index.html'))
    .map((f) => site + f.replace(/index\.html$/, ''))
  const page = await browser.newPage({ baseURL, javaScriptEnabled: false })
  await page.route(
    (url) => url.origin !== baseURL,
    (route) => route.abort(),
  )
  try {
    const robots = await readFile('dist/robots.txt', 'utf8')
    assert.match(robots, /^User-agent: \*$/m)
    assert.match(robots, /^Allow: \/$/m)
    assert.doesNotMatch(robots, /^Disallow:\s*\//im)
    assert.ok(robots.includes('Sitemap: ' + site + '/sitemap-index.xml'))
    const maps = await locations(page, '/sitemap-index.xml')
    const listed = await Promise.all(maps.map((url) => locations(page, new URL(url).pathname)))
    assert.deepEqual(listed.flat().sort(), pages.sort(), 'Sitemap must list every page exactly once')

    const routes = new Set(['/'])
    const covers = new Set()
    const descriptions = new Set()
    for (const path of routes) {
      assert.equal((await page.goto(path)).status(), 200, path)
      const { title, canonical, meta, links, schema, article } = await page.evaluate(() => ({
        title: document.title,
        canonical: [...document.querySelectorAll('link[rel=canonical]')].map((el) => el.href),
        meta: Object.fromEntries(
          [...document.querySelectorAll('meta')].map((el) => [
            el.name || el.getAttribute('property'),
            el.content,
          ]),
        ),
        links: [...document.links].map((a) => a.href),
        schema: [...document.querySelectorAll('script[type="application/ld+json"]')].flatMap((el) =>
          JSON.parse(el.textContent),
        ),
        article: !!document.querySelector('article'),
      }))
      assert.deepEqual(canonical, [site + path], path)
      assert.match(title, /Enkada/, path)
      assert.doesNotMatch(title, /Kirill/i, path)
      assert.doesNotMatch(meta.robots ?? '', /noindex/i, path)
      assert.ok(
        meta.description && !descriptions.has(meta.description),
        'Missing or repeated description on ' + path,
      )
      descriptions.add(meta.description)
      assert.equal(meta['og:url'], site + path)
      assert.equal(meta['og:site_name'], 'Enkada')
      assert.equal(meta['og:locale'], 'en_US')
      assert.equal(meta['og:type'], article ? 'article' : 'website', path)
      assert.equal(meta['og:image:type'], 'image/jpeg')
      assert.equal(meta['og:image:width'], '1200')
      assert.equal(meta['og:image:height'], '630')
      assert.equal(meta['twitter:card'], 'summary_large_image')
      const cover = site + '/share/' + (path.split('/').filter(Boolean).at(-1) ?? 'home') + '.jpg'
      assert.ok(meta['og:image:alt']?.trim(), path)
      for (const prefix of ['og:', 'twitter:']) {
        assert.equal(meta[prefix + 'title'], title, path)
        assert.equal(meta[prefix + 'description'], meta.description, path)
        assert.equal(meta[prefix + 'image'], cover, path)
        assert.equal(meta[prefix + 'image:alt'], meta['og:image:alt'], path)
      }
      covers.add(cover)
      if (path === '/') {
        const person = schema.find((s) => s['@type'] === 'Person')
        const website = schema.find((s) => s['@type'] === 'WebSite')
        assert.equal(person?.alternateName, 'Enkada')
        assert.equal(person['@id'], site + '/#person')
        assert.equal(website?.url, site + '/')
        assert.equal(website.author['@id'], person['@id'])
      }
      for (const href of links) {
        const { origin, pathname } = new URL(href)
        if (origin !== baseURL && origin !== site) continue
        if (pathname.endsWith('/')) routes.add(pathname)
        else assert.ok(files.has(pathname), path + ' links to missing ' + href)
      }
    }
    assert.deepEqual([...routes].map((path) => site + path).sort(), pages, 'Unreachable pages')
    assert.equal((await page.goto('/music/')).status(), 404)
    assert.equal(await page.locator('meta[name=robots][content=noindex]').count(), 1)
    assert.equal(await page.locator('link[rel=canonical], meta[property="og:url"]').count(), 0)
    const hashes = await Promise.all([...covers].map(checkCover))
    assert.equal(new Set(hashes).size, pages.length, 'Each page needs a distinct share cover')
  } finally {
    await page.close()
  }
}
