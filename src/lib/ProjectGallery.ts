import { fullImage } from './fullImage'

// Each thumbnail is an ordinary link to its full-size file without JavaScript.
export function initGallery(dialog: HTMLDialogElement) {
  const links = Array.from(document.querySelectorAll<HTMLAnchorElement>('[data-screen]'))
  const canvas = dialog.querySelector<HTMLElement>('.canvas')!
  const image = canvas.querySelector('img')!
  const zoom = dialog.querySelector<HTMLButtonElement>('[data-zoom]')!
  const count = dialog.querySelector('output')!
  const caption = dialog.querySelector('p')!
  let index = 0

  function setZoom(on: boolean) {
    dialog.classList.toggle('zoomed', on)
    zoom.querySelector('span')!.textContent = on ? 'Fit' : 'Zoom'
    zoom.setAttribute('aria-label', on ? 'Fit screenshot' : 'Zoom in')
  }

  function show(n: number) {
    index = (n + links.length) % links.length
    setZoom(false)
    const shot = links[index].querySelector('img')!
    caption.textContent = links[index].dataset.caption ?? shot.alt
    fullImage(image, links[index], caption.textContent)
    count.textContent = `${index + 1} / ${links.length}`
    if (!dialog.open) {
      // WebKit can leave the focus inside a dismissed dialog after a tap.
      // Give native focus restoration the same target as keyboard activation.
      links[index].focus({ preventScroll: true })
      dialog.showModal()
    }
  }

  for (const [i, link] of links.entries()) {
    link.addEventListener('click', (event) => {
      if (event.ctrlKey || event.shiftKey || event.altKey || event.metaKey) return
      event.preventDefault()
      show(i)
    })
  }
  dialog.querySelector('[data-prev]')!.addEventListener('click', () => show(index - 1))
  dialog.querySelector('[data-next]')!.addEventListener('click', () => show(index + 1))
  dialog.querySelector('[data-close]')!.addEventListener('click', () => dialog.close())
  dialog.addEventListener('keydown', (event) => {
    if (event.target === canvas) {
      if (event.key === 'Enter' || event.key === ' ') {
        event.preventDefault()
        toggleZoom()
        return
      }
      if (dialog.classList.contains('zoomed')) return
    }
    if (links.length < 2 || event.altKey || event.metaKey || event.ctrlKey) return
    if (event.key === 'ArrowLeft' || event.key === 'ArrowRight') {
      event.preventDefault()
      show(index + (event.key === 'ArrowLeft' ? -1 : 1))
    }
  })

  // Keep the part the reader clicked in the middle when zooming in.
  function toggleZoom(x = 0.5, y = 0.5) {
    if (!image.complete || !image.naturalWidth) return
    if (dialog.classList.contains('zoomed')) {
      setZoom(false)
      return
    }
    const width = Math.max(image.naturalWidth, image.clientWidth * 2)
    image.style.setProperty('--zoom-width', `${width}px`)
    setZoom(true)
    canvas.scrollTo(
      x * image.clientWidth - canvas.clientWidth / 2,
      y * image.clientHeight - canvas.clientHeight / 2,
    )
  }
  zoom.addEventListener('click', () => toggleZoom())

  // Only intercept a horizontal swipe while fitted. Zoomed touch gestures
  // stay native so readers can pan around a full-resolution screenshot.
  let swipe: PointerEvent | undefined
  let dragged = false
  canvas.addEventListener('pointerdown', (event) => {
    if (!event.isPrimary) {
      swipe = undefined
      dragged = true
      return
    }
    dragged = false
    const zoomed = dialog.classList.contains('zoomed')
    if (event.pointerType === 'touch' && !zoomed && links.length > 1) swipe = event
    if (event.pointerType !== 'mouse' || event.target !== image || event.button || !zoomed) return
    const { scrollLeft, scrollTop } = canvas
    image.setPointerCapture(event.pointerId)
    image.onpointermove = (move) => {
      const dx = event.clientX - move.clientX
      const dy = event.clientY - move.clientY
      if (Math.hypot(dx, dy) > 3) dragged = true
      canvas.scrollTo(scrollLeft + dx, scrollTop + dy)
    }
  })
  image.onlostpointercapture = () => {
    image.onpointermove = null
  }
  canvas.addEventListener('pointercancel', () => {
    swipe = undefined
  })
  canvas.addEventListener('pointerup', (event) => {
    if (swipe?.pointerId !== event.pointerId) return
    const dx = event.clientX - swipe.clientX
    const dy = event.clientY - swipe.clientY
    swipe = undefined
    dragged = Math.hypot(dx, dy) > 10
    if (Math.abs(dx) >= 45 && Math.abs(dx) > Math.abs(dy) * 1.5) show(index + (dx < 0 ? 1 : -1))
  })
  canvas.addEventListener('click', (event) => {
    if (dragged || canvas.hasAttribute('aria-busy')) return
    if (event.target === image)
      toggleZoom(event.offsetX / image.clientWidth, event.offsetY / image.clientHeight)
    if (event.target === canvas) dialog.close()
  })
}
