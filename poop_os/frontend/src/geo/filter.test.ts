import { describe, expect, it } from "vitest"
import { filterEvents, heroInstant, type TimeRange } from "./filter"

const now = new Date("2026-11-17T12:00:00Z")
const zone = "Europe/Berlin"
const events = [
  { occurred_at: "2026-11-17T08:00:00+00:00" },
  { occurred_at: "2026-10-01T08:00:00+00:00" },
]
const stats = { last_poop: { occurred_at: "2026-11-17T08:00:00+00:00" } }

describe("heroInstant", () => {
  it("stays on the global last event when the map filter changes", () => {
    const week: TimeRange = { kind: "days", days: 7 }
    const custom: TimeRange = { kind: "custom", start: "2026-10-01", end: "2026-10-02" }
    const filtered = filterEvents(events, week, now, zone)
    const older = filterEvents(events, custom, now, zone)
    expect(filtered.map((event) => event.occurred_at)).toEqual(["2026-11-17T08:00:00+00:00"])
    expect(older.map((event) => event.occurred_at)).toEqual(["2026-10-01T08:00:00+00:00"])
    expect(heroInstant(stats)).toBe("2026-11-17T08:00:00+00:00")
    expect(heroInstant(stats)).not.toBe(older[0].occurred_at)
  })
})
