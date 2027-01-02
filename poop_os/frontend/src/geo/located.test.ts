import { expect, it } from "vitest"
import { analysis } from "./analytics"
import { clusterEvents, locatedPoints } from "./cluster"
import type { EventItem } from "../types"

const entry = (id: string, latitude: number | null, longitude: number | null) =>
  ({ id, latitude, longitude, occurred_at: "2026-11-17T08:30:00Z" }) as EventItem
const events = [entry("a", 10, 20), entry("b", null, null), entry("c", 0, 0)]

it("keeps entries without a place off the map", () => {
  const points = locatedPoints(events)
  expect(points.map((p) => p.id)).toEqual(["a", "c"])
  expect(points[1]).toEqual({ id: "c", latitude: 0, longitude: 0, occurredAt: "2026-11-17T08:30:00Z" })
  expect(clusterEvents(points, 25)).toHaveLength(2)
  expect(clusterEvents(locatedPoints([events[1]]), 25)).toEqual([])
})
it("still counts them in statistics", () => {
  expect(analysis(events, "Europe/Berlin").days.get("2026-11-17")).toBe(3)
})
