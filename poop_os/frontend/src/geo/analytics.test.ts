import { expect, it } from "vitest"
import { analysis } from "./analytics"
import type { EventItem } from "../types"
const run = (items: string[]) =>
  analysis(
    items.map((occurred_at) => ({ occurred_at }) as EventItem),
    "Europe/Berlin",
  )
it("groups in local dates and measures gaps on the timeline through DST", () => {
  const a = run(["2026-03-29T01:15Z", "2026-03-28T23:15Z", "2026-03-29T00:55Z"])
  expect(a.days.size).toBe(1)
  expect(a.hours[3]).toBe(1)
  expect(a.gaps).toEqual([20, 100])
  expect(a.close.length).toBe(1)
  expect(a.quantiles[1]).toBe(60)
})
it("does not count missing days as recorded days", () => {
  const a = run(["2026-01-01T22:00Z", "2026-01-02T00:30Z", "2026-01-04T00:30Z"])
  expect(a.bestRun).toBe(2)
  expect(a.span).toBe(4)
  expect(a.peakCount).toBe(3)
  expect(run([]).span).toBe(0)
})
