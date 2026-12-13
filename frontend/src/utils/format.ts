export function money(value: string | null) {
  if (value === null) return 'Not specified'
  const amount = Number(value)
  return new Intl.NumberFormat('en-IN', { style: 'currency', currency: 'INR', maximumFractionDigits: Number.isInteger(amount) ? 0 : 2 }).format(amount)
}
export function dateLabel(value: string, options?: Intl.DateTimeFormatOptions) {
  return new Intl.DateTimeFormat('en-IN', { day: 'numeric', month: 'short', year: 'numeric', timeZone: 'Asia/Kolkata', ...options })
    .format(new Date(value.length === 10 ? value + 'T00:00:00+05:30' : value))
}
export const visitDateTime = (date: string, time: string) => date + 'T' + time + '+05:30'
export function timeLabel(value: string) { return dateLabel(value, { day: undefined, month: undefined, year: undefined, hour: 'numeric', minute: '2-digit' }) }
export function istInput(value: string) {
  const parts = new Intl.DateTimeFormat('en-CA', { timeZone: 'Asia/Kolkata', year: 'numeric', month: '2-digit', day: '2-digit', hour: '2-digit', minute: '2-digit', hourCycle: 'h23' }).formatToParts(new Date(value))
  const get = (name: string) => parts.find(part => part.type === name)!.value
  return get('year') + '-' + get('month') + '-' + get('day') + 'T' + get('hour') + ':' + get('minute')
}
export function dueIso(value: string) { return new Date(value + (value.length === 16 ? ':00' : '') + '+05:30').toISOString() }
export const initials = (name: string) => name.trim().split(/\s+/).slice(0, 2).map(part => part[0]).join('').toUpperCase()
export function changedFields<T extends object>(original: T, next: T): Partial<T> {
  return Object.fromEntries(Object.entries(next).filter(([key, value]) => original[key as keyof T] !== value)) as Partial<T>
}
