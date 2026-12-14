// On a slow connection browsers can display the previous image under the new
// caption. Show the selected thumbnail until its own full-size file is ready.
export function fullImage(image: HTMLImageElement, link: HTMLAnchorElement, alt: string) {
  const frame = image.parentElement!
  const thumbnail = link.querySelector('img')!
  image.alt = alt
  image.src = link.href

  const ready = () => {
    frame.removeAttribute('aria-busy')
    frame.style.removeProperty('--thumbnail')
  }
  image.onload = ready
  image.onerror = () => {
    image.onerror = null
    ready()
    if (image.src !== thumbnail.src) image.src = thumbnail.src
  }
  if (image.complete && image.naturalWidth) return ready()
  frame.setAttribute('aria-busy', 'true')
  frame.style.setProperty('--thumbnail', `url("${thumbnail.src}")`)
}
