import { dayKey, zonedParts, shiftDay } from "./time"
import type { EventItem } from "../types"

export const week = ["Mo", "Di", "Mi", "Do", "Fr", "Sa", "So"]
export const pad = (n: number) => String(n).padStart(2, "0")
export function duration(minutes: number) {
  if (!Number.isFinite(minutes)) return "–"
  const n = Math.round(minutes)
  return n >= 60 ? Math.floor(n / 60) + " h " + pad(n % 60) + " min" : n + " min"
}
export function percentile(sorted: number[], q: number) {
  if (!sorted.length) return NaN
  const i = (sorted.length - 1) * q
  return sorted[Math.floor(i)] + (i % 1) * (sorted[Math.ceil(i)] - sorted[Math.floor(i)])
}
export function analysis(events: EventItem[], zone: string) {
  const hours = Array<number>(24).fill(0),
    days = new Map<string, number>(),
    weekdays = Array<number>(7).fill(0)
  const matrix = week.map(() => Array<number>(8).fill(0))
  const gaps: number[] = [],
    close: EventItem[] = []
  const ordered = [...events].sort((a, b) => Date.parse(a.occurred_at) - Date.parse(b.occurred_at))
  const months = new Map<string, number>()
  let bestRun = 0,
    run = 0,
    prev = ""
  ordered.forEach((e, i) => {
    const date = new Date(e.occurred_at)
    const day = dayKey(date, zone),
      hour = +zonedParts(date, zone).hour
    const weekday = (new Date(day).getUTCDay() + 6) % 7
    hours[hour]++
    weekdays[weekday]++
    matrix[weekday][Math.floor(hour / 3)]++
    if (!days.has(day)) {
      run = prev && shiftDay(prev, 1) === day ? run + 1 : 1
      bestRun = Math.max(bestRun, run)
      prev = day
    }
    days.set(day, (days.get(day) || 0) + 1)
    const m = day.slice(0, 7)
    months.set(m, (months.get(m) || 0) + 1)
    if (i) {
      const diff = (date.getTime() - Date.parse(ordered[i - 1].occurred_at)) / 60000
      gaps.push(diff)
      if (diff <= 30) close.push(e)
    }
  })
  const dates = [...days.keys()]
  const span = dates.length
    ? 1 + Math.round((Date.parse(dates.at(-1)!) - Date.parse(dates[0])) / 86400000)
    : 0
  gaps.sort((a, b) => a - b)
  const windows = hours.map((n, i) => n + hours[(i + 1) % 24] + hours[(i + 2) % 24])
  const peak = windows.indexOf(Math.max(...windows))
  return {
    hours,
    days,
    weekdays,
    matrix,
    months,
    dates,
    span,
    bestRun,
    close,
    peak,
    peakCount: windows[peak],
    gaps,
    quantiles: [0.25, 0.5, 0.75].map((q) => percentile(gaps, q)),
  }
}
