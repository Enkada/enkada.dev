// Render unfurls from the actual wordmark, fonts, film and project miniatures.
// Run against a fresh dist/ so the article captions match the Projects page.
import { mkdir } from 'node:fs/promises'
import { preview } from 'astro'
import { chromium } from 'playwright'
import sharp from 'sharp'

const server = await preview({ server: { host: '127.0.0.1', port: 4792 }, logLevel: 'error' })
const browser = await chromium.launch()
try {
  await mkdir('public/share', { recursive: true })
  const page = await browser.newPage({
    baseURL: 'http://127.0.0.1:' + server.port,
    viewport: { width: 1200, height: 630 },
    deviceScaleFactor: 2,
    reducedMotion: 'reduce',
  })
  await page.goto('/projects/')
  const articles = await page.locator('[data-project]').evaluateAll((nodes) =>
    nodes.map((node) => ({
      id: node.querySelector('[data-subject]').dataset.subject,
      title: node.querySelector('h2').textContent.trim(),
      text: node.querySelector('.caption p').textContent,
      year: node.querySelector('.meta').textContent.trim().slice(0, 4),
    })),
  )
  await page.goto('/')
  const logo = await page.locator('svg.name').evaluate((node) => node.outerHTML)
  await page.addStyleTag({
    content: `
    body.card { overflow:hidden; padding: 0 0 0 76px; display:flex; flex-direction:column;
      align-items:flex-start; justify-content:center; position:relative;
      background: radial-gradient(ellipse 52% 70% at 79% 50%, #28696490, transparent),
        linear-gradient(90deg, #041318 12%, #041318f5 45%, #041318bb),
        url(/city/canal.webp) center / cover; }
    body.scene { background: linear-gradient(90deg, #020e14ed, #020e14ba 35%, transparent 64%),
      url(/city/canal.webp) center / cover; }
    .card .name { font-size: 154px; }
    .card h1 { font: 800 86px/1.05 var(--display); letter-spacing:-.05em; max-width:556px;
      margin:26px 0; text-wrap:balance; }
    .card p { font: 520 34px/1.35 var(--display); color:#c0d3d4; max-width:507px; text-wrap:balance }
    .card aside { font: 600 26px/1 var(--mono); color:var(--accent); letter-spacing:.045em }
    .card aside span { color:var(--muted) }
    .scene aside { color:#d5e7e6; margin-top:28px; font-size:22px; text-transform:uppercase;
      letter-spacing:.12em }
    .card figure { position:absolute; inset:0 0 0 605px; display:grid;place-items:center; }
    .card figure img { position:absolute; max-width:none; width:505px; filter:drop-shadow(0 26px 22px #0007); }
    .card figure.article { right:30px }
    .card figure.article img { width:614px }
    .card figure.fumo img { width:310px; top:153px; left:12px; transform:rotate(-9deg) }
    .card figure.fumo img+img { left:250px; transform:rotate(9deg) }
    .card figure.fumo img:last-child { width:365px; left:103px; top:176px; transform:none }
  `,
  })
  const cards = [
    { id: 'home' },
    {
      id: 'projects',
      title: 'Projects',
      text: 'From my first blog engine to the film behind enkada.dev.',
    },
    { id: 'uses', title: 'Uses', text: 'The hardware and software I use every day.' },
    { id: 'fumo', title: 'Fumos', text: 'My Touhou plush collection and wishlist.' },
    ...articles,
  ]
  for (const card of cards) {
    await page.evaluate(
      async ({ logo, card: { id, title, text, year } }) => {
        const body = document.body
        body.className = id === 'home' ? 'card scene' : 'card'
        if (id === 'home') {
          body.innerHTML = logo + '<aside>Software engineer</aside>'
        } else {
          body.innerHTML = '<aside>enkada.dev</aside><h1></h1><p></p><figure></figure>'
          if (year) body.querySelector('aside').innerHTML += '<span> / ' + year + '</span>'
          body.querySelector('h1').textContent = title
          body.querySelector('p').textContent = text
          const art = body.querySelector('figure')
          art.className = year ? 'article' : id
          const sources = year
            ? ['/exhibits/' + id + '.webp']
            : id === 'fumo'
              ? ['reimu', 'marisa', 'cirno'].map((name) => '/fumos/' + name + '.png')
              : ['/objects/' + id + '.webp']
          await Promise.all(
            sources.map((src) => {
              const image = new Image()
              image.src = src
              art.append(image)
              return image.decode()
            }),
          )
        }
        await document.fonts.ready
      },
      { logo, card },
    )
    await sharp(await page.screenshot())
      .resize(1200, 630)
      .jpeg({ quality: 92, chromaSubsampling: '4:4:4' })
      .toFile('public/share/' + card.id + '.jpg')
  }
} finally {
  await browser.close()
  await server.stop()
}
