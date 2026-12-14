# enkada.dev

Kirill’s personal site, built with Astro and TypeScript. **Last Train** is the view from an upper floor over a canal. A six-car commuter train passes the window of Sara’s café. Everything in the scene is decorative. The three illustrated links under the bio open Projects, Uses and Fumos.

![Home with the night train](public/preview.jpg)

## Run locally

Use Node.js 22.24 and npm. The site includes its fonts, photographs and finished artwork. The project pins a local Node runtime for npm scripts. Astro 7 requires Node 22.23.4 or newer, so an older system Node can produce engine warnings during installation. Stop the local dev server before reinstalling dependencies on Windows.

```sh
npm ci
npm run dev
```

Open [the local site](http://localhost:4321/). To check and serve a production build, run these commands from the repository root.

```sh
npm run build
npx playwright install chromium
npm test
npm run preview
```

Astro checks types and writes eleven public pages, the 404 page, image derivatives and a sitemap to `dist/`. The Playwright suite launches a private preview of that directory and stops it when done. It also crawls the site with scripts disabled, checks the sitemap and robots rules, and validates every social preview. An optional `PORT` environment variable selects its port. Install other engines with `npx playwright install firefox webkit` and set `BROWSER` to `firefox` or `webkit` before running the same test. In PowerShell, use `$env:BROWSER = 'firefox'`. Run `npm run format` to format the website and tests.

## Edit content

| Change | Source |
| --- | --- |
| Name, bio and illustrated links | [Homepage](src/pages/index.astro), [hand-lettered wordmark](src/components/Wordmark.astro) and [styles](src/styles/home.css) |
| Social links and age | [Profiles](src/data/socials.ts) and [age calculation](src/lib/age.ts) |
| Tab name and Sara’s original pixel art | [Page metadata](src/layouts/Layout.astro), [favicon](public/icon.png) and [touch icon](public/apple-touch-icon.png) |
| Projects and 28 original screenshots | [Projects](src/data/projects.ts), [articles](src/pages/projects/) and [screens](public/screens/) |
| Website editions and comparison | [Captures](public/archive/), [city study](src/components/CityStudy.astro) and [gallery](src/components/ProjectGallery.astro) |
| Project miniatures | [Exhibit](src/components/Exhibit.astro), [Blender models](art/exhibits.py) and [transparent WebPs](public/exhibits/) |
| Hardware, software and 24 icons | [Equipment data](src/data/uses.ts) and [icons](src/components/Equipment.astro) |
| Ownership, wishlist and 16 original photographs | [Collection](src/data/fumos.ts) and [photos](public/fumos/) |
| Playback and still-image fallback | [City](src/components/City.astro) and [framing](src/styles/city.css) |
| Responsive images and social previews | [Thumbnail generation](src/pages/thumb/), [card renderer](art/covers.mjs) and [share cards](public/share/) |
| Shared typography, navigation, scrollbars and motion | [Layout](src/layouts/Layout.astro) and [global styles](src/styles/global.css) |

The homepage computes the project and collection counts from the lists. Age uses the calendar in Moscow. The static page includes the build-time value, and the browser updates it on entry, on return and every minute. Fumo photos and project screenshots remain ordinary full-size links when JavaScript is unavailable.

Each project needs a matching 1440 × 900 transparent image in `public/exhibits/<slug>.webp`. The two-column list and the article use this model. Original screenshots appear only in the article. The image follows the link into the article when the browser supports View Transitions. Browser Back restores the last selected link and scroll position.

The project list runs newest first. The 2025 edition at `/projects/enkada-dev/` retains its original year, Claude credits and repository link. Its Astro port was completed in July 2026. The 13 December 2026 entry at `/projects/last-train/` covers this build with Codex and 6.3 Astra. Credits describe the models used to build the projects. The Telegram bot can use different models at runtime.

The Last Train gallery presents the desktop capture, clay study, full night frame and phone capture in that order. The middle two also form an interactive comparison with a common camera. Use a horizontal drag or the arrow keys to compare them. Gallery navigation supports arrow keys and swipes. Panning takes over while zoomed. Escape closes the viewer.

Astro’s client router carries the same city and playback controls between pages. Manrope and JetBrains Mono are embedded in the shared stylesheet so the browser has the Latin font data before drawing text. Full-page links still work without client routing.

The browser paints a still of the opening pose first. Phones can use a smaller AVIF with a WebP fallback. The page then selects one silent H.264 or VP9 film at 2560 × 1440 or 1152 × 648. Reduced motion, data saving and reported 2G connections start with the still. The button opts into playback or pauses it, including the foreground rain. Hidden tabs pause. If playback fails, the page keeps the still. The clip lasts 22 seconds at 30 fps. There is no audio track.

After changing a project title, summary, model, font or the homepage artwork, run `npm run build`, then `npm run covers` with Playwright Chromium installed. Inspect the 1200 × 630 JPEGs in `public/share/`. Run `npm run build` again to copy them into the release, then `npm test`. The desktop screenshot at `public/preview.jpg` belongs to the article gallery.

## Rebuild the artwork

This is optional. [The art directory](art/) contains the Blender scene generators, the transparent character illustration and the offline compositor. The 3D city, train, bridge, café, computer and headphones are made from scripted geometry. Sara is a new transparent illustration generated from a character render and placed in the modeled room. The plush illustration is the original Cirno photo.

The camera sits 11.36 metres above the water. A virtual second camera below the canal captures the environment for the rippled reflection. The moving pass keeps the rails in the shot to catch the cab lights. The wheels rotate in the same pass as the body. Travel is a constant 216 metres per 22-second circuit. The visible speed varies with perspective. The water meets the masonry at the height of the waves, reconstructed using camera depth. The rail deck and café lights get separate highlight adjustments before bloom. The compositor uses linear HDR color and depth to layer the moving train, fog, cloud cover, glass reflections, steam, rain and water. Film parameters live in [timetable.py](art/timetable.py).

[The breathing pass](art/breath.py) renders 24 poses of hinged layers through the café glass. [The blink pass](art/blink.py) renders seven stages of the upper and lower lids with a curved lash line and dark, matte eye shadow. The compositor plays five breaths and five independently timed blinks in the same 22-second shot. The eyes are open on both sides of the loop and in the poster. The browser decodes a single film. [The clay study](art/maquette.py) uses the opening geometry, matte materials and studio lighting. A shallow relief stands in for the composited canal.

Sara’s [transparent source](art/sara.webp) is 1086 × 1448. The café anchors her sleeve at the tabletop in [corner.py](art/corner.py). The arm, shoulder, braid and eyelid outlines follow the source pixels. The blend regions in [film.py](art/film.py) use the projected 2560 × 1440 frame. When replacing this drawing, check the alignment of the moving parts, the portrait and the phone in the tg-ai-userbot miniature. Refresh the current desktop and phone captures for the Last Train gallery. Keep the 2025 screenshots unchanged.

Tested with Blender 4.5 Cycles and OptiX, Python 3.11 and FFmpeg with libx264 and libvpx-vp9. Put `blender` and `ffmpeg` on PATH. The scripts also recognize FFmpeg under `C:/ffmpeg/bin`. Allow at least 7 GB free for intermediate files in `docs/bridge2/`. From a Python environment with the following dependencies, run the commands in order. The moving pass renders the portions of the loop with visible carriages. Its frame numbers intentionally have a gap while the line is empty.

```sh
python -m pip install numpy==2.2.6 opencv-python==4.12.0.88 OpenEXR==3.5.5 numba==0.61.2
blender -b --factory-startup --python-exit-code 1 -P art/canal.py -- canal 2560 160 --pass plate
blender -b --factory-startup --python-exit-code 1 -P art/canal.py -- reflection 2240 56 --pass mirror
blender -b --factory-startup --python-exit-code 1 -P art/canal.py -- portrait 1080 128 --pass portrait --png
blender -b --factory-startup --python-exit-code 1 -P art/canal.py -- express 2560 48 --pass moving --end 660
blender -b --factory-startup --python-exit-code 1 -P art/canal.py -- still 2560 160 --pass moving --shutter 0
blender -b --factory-startup --python-exit-code 1 -P art/canal.py -- breath 2560 160 --pass breath
blender -b --factory-startup --python-exit-code 1 -P art/canal.py -- blink 2560 320 --pass blink
python art/film.py --poster 0
python art/film.py --film
node art/deliver.mjs
node art/showers.mjs
blender -b --factory-startup --python-exit-code 1 -P art/workstation.py -- 640 64
blender -b --factory-startup --python-exit-code 1 -P art/keepsakes.py
blender -b --factory-startup --python-exit-code 1 -P art/exhibits.py
blender -b --factory-startup --python-exit-code 1 -t 5 -P art/maquette.py
```

For a single lighting study, use `blender -b --factory-startup -P art/canal.py -- study 1440 12 --png`. Inspect the result in `docs/bridge2/study.png`. For color studies after rendering, use `python art/film.py 0 170 330 659`. To inspect the first blink, compare frames 51, 53, 54, 59 and 62 in the desktop and phone videos. Use `--start` and `--end` on the moving pass to resume a range. The end frame is exclusive. For one miniature, append `-- --draft hedgehog` to the exhibits command and inspect `docs/district/hedgehog.webp`. Refresh `public/preview.jpg` from a 1440 × 900 screenshot after changing the home design.

## Deployment

The [GitHub Actions workflow](.github/workflows/deploy.yml) checks pull requests and pushes to `codex/*`. A push to `master` or a manual run on `master` publishes the tested build over restricted SSH and verifies the live HTML and video range response. Keep `__old_stuff/` excluded from synchronization. The archive is outside this deployment target.

The [2025 edition](https://projects.enkada.dev/enkada-dev/) lives on the [archive branch](https://github.com/Enkada/enkada.dev/tree/archive/2025). The [v2025 tag](https://github.com/Enkada/enkada.dev/tree/v2025) preserves the unmodified root installation.

Publish only the checked contents of `dist/`. The owner cleared the original screenshots for this release. Review any new screenshots for personal information. Private research, visual comparisons, checks and render intermediates live in the ignored `docs/` folder.

The canonical origin is `https://enkada.dev`. Serve directory indexes at trailing-slash paths. The old Apache rules redirected those paths in the opposite direction. Check both versions of each legacy URL for redirect loops, including cached redirects. Serve `404.html` with HTTP 404 for unknown paths, including the retired music page.

Verify HTTPS, text compression, MIME types for AVIF, WebP, MP4 and WebM, and HTTP 206 byte ranges for both video formats. Revalidate HTML, sitemap files and stable media paths on updates. Reserve long immutable caching for fingerprinted assets under `/_astro/`. Check a cold mobile visit and fetch the social images from the public origin after cutover.
