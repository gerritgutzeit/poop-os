import { dayKey, shiftDay, wallTimeToUtc } from "./time"

export type TimeRange =
  | { kind: "all" }
  | { kind: "days"; days: 7 | 30 }
  | { kind: "custom"; start: string; end: string }

export function heroInstant(stats: { last_poop: { occurred_at: string } | null }): string | null {
  return stats.last_poop?.occurred_at ?? null
}

export function filterEvents<T extends { occurred_at: string }>(
  events: T[],
  range: TimeRange,
  now: Date,
  timeZone: string,
): T[] {
  if (range.kind === "all") return events
  let start: Date
  let end: Date | null = null
  if (range.kind === "days") {
    const startDay = shiftDay(dayKey(now, timeZone), -(range.days - 1))
    start = wallTimeToUtc(`${startDay}T00:00:00`, timeZone)
  } else {
    start = wallTimeToUtc(`${range.start}T00:00:00`, timeZone)
    end = wallTimeToUtc(`${shiftDay(range.end, 1)}T00:00:00`, timeZone)
  }
  return events.filter((event) => {
    const time = new Date(event.occurred_at).getTime()
    if (time < start.getTime()) return false
    if (end && time >= end.getTime()) return false
    return true
  })
}
