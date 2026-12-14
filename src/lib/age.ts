const dateInMoscow = new Intl.DateTimeFormat('en-CA', {
  timeZone: 'Europe/Moscow',
  year: 'numeric',
  month: '2-digit',
  day: '2-digit',
})

export function ageAt(now: Date) {
  const values = Object.fromEntries(
    dateInMoscow.formatToParts(now).map(({ type, value }) => [type, Number(value)]),
  )
  return values.year - 2003 - Number(values.month < 2 || (values.month === 2 && values.day < 17))
}
