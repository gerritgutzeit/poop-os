import { language, locale, t } from "../i18n"
export type ZonedParts = {
  year: string
  month: string
  day: string
  hour: string
  minute: string
  second: string
}

const formats = new Map<string, Intl.DateTimeFormat>()
export function zonedParts(date: Date, timeZone: string): ZonedParts {
  const format =
    formats.get(timeZone) ??
    new Intl.DateTimeFormat("en-US", {
      timeZone,
      hourCycle: "h23",
      year: "numeric",
      month: "2-digit",
      day: "2-digit",
      hour: "2-digit",
      minute: "2-digit",
      second: "2-digit",
    })
  formats.set(timeZone, format)
  const parts: Record<string, string> = {}
  for (const part of format.formatToParts(date)) {
    if (part.type !== "literal") parts[part.type] = part.value
  }
  return {
    year: parts.year,
    month: parts.month,
    day: parts.day,
    hour: parts.hour === "24" ? "00" : parts.hour,
    minute: parts.minute,
    second: parts.second,
  }
}

export function dayKey(date: Date, timeZone: string): string {
  const parts = zonedParts(date, timeZone)
  return `${parts.year}-${parts.month}-${parts.day}`
}

export function shiftDay(day: string, days: number): string {
  const [year, month, date] = day.split("-").map(Number)
  const shifted = new Date(Date.UTC(year, month - 1, date))
  shifted.setUTCDate(shifted.getUTCDate() + days)
  return shifted.toISOString().slice(0, 10)
}

export function wallTimeToUtc(value: string, timeZone: string): Date {
  const match = /^(\d{4})-(\d{2})-(\d{2})T(\d{2}):(\d{2})(?::(\d{2}))?$/.exec(value)
  if (!match) throw new Error("invalid wall time")
  const year = Number(match[1])
  const month = Number(match[2])
  const day = Number(match[3])
  const hour = Number(match[4])
  const minute = Number(match[5])
  const second = Number(match[6] ?? "0")
  const desired = Date.UTC(year, month - 1, day, hour, minute, second)
  let guess = desired
  for (let attempt = 0; attempt < 3; attempt += 1) {
    const parts = zonedParts(new Date(guess), timeZone)
    const asUtc = Date.UTC(
      Number(parts.year),
      Number(parts.month) - 1,
      Number(parts.day),
      Number(parts.hour),
      Number(parts.minute),
      Number(parts.second),
    )
    const next = guess + (desired - asUtc)
    if (next === guess) break
    guess = next
  }
  return new Date(guess)
}

export function nowWall(timeZone: string, now = new Date()): string {
  const parts = zonedParts(now, timeZone)
  return `${parts.year}-${parts.month}-${parts.day}T${parts.hour}:${parts.minute}`
}

export function formatRelative(iso: string, now: Date): string {
  const diff = now.getTime() - new Date(iso).getTime()
  if (diff < 60_000) return language.value === "en" ? "Just now" : "Gerade eben"
  const minutesTotal = Math.floor(diff / 60_000)
  const days = Math.floor(minutesTotal / (60 * 24))
  const hours = Math.floor((minutesTotal - days * 24 * 60) / 60)
  const minutes = minutesTotal % 60
  if (language.value === "en") {
    if (days)
      return [days === 1 ? "1 day" : days + " days", hours ? hours + " hr" : "", "ago"]
        .filter(Boolean)
        .join(" ")
    return [hours ? hours + " hr" : "", minutes ? minutes + " min" : "", "ago"].filter(Boolean).join(" ")
  }
  if (days >= 1) {
    const label = days === 1 ? "1 Tag" : `${days} Tagen`
    return hours > 0 ? `Vor ${label} ${hours} Std.` : `Vor ${label}`
  }
  if (hours >= 1 && minutes > 0) return `Vor ${hours} Std. ${minutes} Min.`
  if (hours >= 1) return `Vor ${hours} Std.`
  return `Vor ${minutes} Min.`
}

export function formatAbsolute(iso: string, now: Date, timeZone: string): string {
  const then = new Date(iso)
  const thenDay = dayKey(then, timeZone)
  const nowDay = dayKey(now, timeZone)
  const parts = zonedParts(then, timeZone)
  const clock = `${parts.hour}:${parts.minute}${language.value === "de" ? " Uhr" : ""}`
  if (thenDay === nowDay) return `${t("Heute")} · ${clock}`
  if (thenDay === shiftDay(nowDay, -1)) return `${t("Gestern")} · ${clock}`
  const sameYear = thenDay.slice(0, 4) === nowDay.slice(0, 4)
  const date = new Intl.DateTimeFormat(locale.value, {
    timeZone,
    day: "numeric",
    month: "short",
    year: sameYear ? undefined : "numeric",
  }).format(then)
  return `${date} · ${clock}`
}
