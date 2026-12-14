# Working on enkada.dev

## Local workflow

- Work in this checkout on local `master`. Keep commits scoped to the task. Treat the adjacent Astro and Vue projects as read-only data sources.
- Keep research, design reviews, screenshots, intermediate renders and local notes in the ignored `docs/` directory. Put finished web assets in `public/` and their production sources in `art/`.
- Use terminal commands and headless Playwright for screenshots and tests. Use computer use only if the owner expressly requests it.
- Run `npm ci` when needed, then `npm run build` and `npm test`. The tests use the current build in `dist/`. See the README for other browser engines and the optional Blender workflow.
- Keep changes local unless the owner asks for a push or deployment. Review personal information in the original screenshots before publication.

## Content

- Keep Enkada, Kirill’s first-person bio, social links and calculated age. Preserve the accent color on Kirill and Codex. Codex is the coding agent. Keep music and skill lists out of the current site. Describe hand-written code only in its historical context.
- Keep the original pixel-art Sara favicon. Use Enkada in tab and sharing titles and keep Kirill in the bio.
- Keep the previous site at /projects/enkada-dev/ separate from /projects/last-train/. Preserve edition dates, original build credits and archived screenshots. Verify both full-size images in the clay comparison and keep the lens and train position aligned.
- Preserve the original Fumo photographs and article screenshots. A shopper should recognize each plush and see either Owned or Wishlist without hovering. Keep full-size image links accessible without scripts. Give every project an original miniature in public/exhibits, matching the slug. Keep article screenshots off the index.
- Use only the character model renders as references for new Sara art. Exclude all selfie sources. Keep Sara as a transparent illustration inside the 3D café. Model the rest of the scene separately.

## Design and verification

- Keep the dark palette and aquamarine accent. Start with the name, then the short introduction, contact links and compact illustrated destinations. The scenery has no hidden navigation. Avoid redundant home links, logo buttons and trailing periods on headings.
- Keep the film silent. Honor reduced motion, data saving, missing codecs, hidden tabs and explicit pause. Keep one city and playback state across the routes. Preserve the camera aspect ratio, constant track speed and double braids in the café. When changing the render, compare the poster to frame zero, check the loop boundary and verify both phone and desktop encodes.
- Check a small laptop, 5:4 display, large desktop, ultrawide and phone. Home and Uses should fit on ordinary desktops. Let short screens and zoomed layouts scroll naturally.
- Measure scroll and viewport dimensions with visible scrollbars during hover, keyboard focus and blur. Bound decorative effects locally. Keep navigation, typography and link positions stable.
- Verify all four contacts, three destinations, equipment icons, photo filters, dialogs and galleries with keyboard, touch and reduced motion. Verify shared transitions with Back and Forward. Do a cold load with no external font requests. Check the basic routes and original images with scripting disabled.
- Check the sticky header during transitions at deep scroll offsets. Test the comparison with horizontal drags and vertical page scrolls. A page scroll should leave its value unchanged.
- On the return home, the header and its glass backing should fade together. Keep the skyline pixel check in the Chromium suite.
