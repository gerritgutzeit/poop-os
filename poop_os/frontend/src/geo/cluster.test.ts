import { describe, expect, it } from "vitest"
import { CLUSTER_COLORS, clusterEvents, colorForCount, moveNorth, type GeoPoint } from "./cluster"

function point(id: string, latitude: number, longitude: number, occurredAt = "2026-11-17T08:00:00+00:00"): GeoPoint {
  return { id, latitude, longitude, occurredAt }
}

describe("clusterEvents", () => {
  it("does not chain points four meters apart into one group", () => {
    const origin = { latitude: 53.55, longitude: 9.99 }
    const points = Array.from({ length: 7 }, (_, index) => {
      const moved = moveNorth(origin.latitude, origin.longitude, index * 4)
      return point(String.fromCharCode(97 + index), moved.latitude, moved.longitude)
    })
    const clusters = clusterEvents(points, 5)
    expect(clusters.reduce((sum, cluster) => sum + cluster.count, 0)).toBe(7)
    expect(Math.max(...clusters.map((cluster) => cluster.count))).toBeLessThanOrEqual(2)
    expect(clusters.length).toBeGreaterThanOrEqual(4)
  })

  it("groups identical coordinates", () => {
    const points = ["a", "b", "c", "d"].map((id) => point(id, 53.55, 9.99))
    const clusters = clusterEvents(points, 5)
    expect(clusters).toHaveLength(1)
    expect(clusters[0].count).toBe(4)
    expect(clusters[0].latitude).toBe(53.55)
    expect(clusters[0].longitude).toBe(9.99)
  })

  it("keeps distant points apart and uses a real point as the marker", () => {
    const points = [point("a", 53.55, 9.99), point("b", 53.551, 9.99)]
    const clusters = clusterEvents(points, 5)
    expect(clusters).toHaveLength(2)
    for (const cluster of clusters) {
      expect(points.some((item) => item.latitude === cluster.latitude && item.longitude === cluster.longitude)).toBe(true)
    }
  })
})

describe("colorForCount", () => {
  it("follows the four thresholds", () => {
    expect(colorForCount(1)).toBe(CLUSTER_COLORS.single)
    expect(colorForCount(2)).toBe(CLUSTER_COLORS.few)
    expect(colorForCount(3)).toBe(CLUSTER_COLORS.few)
    expect(colorForCount(4)).toBe(CLUSTER_COLORS.some)
    expect(colorForCount(6)).toBe(CLUSTER_COLORS.some)
    expect(colorForCount(7)).toBe(CLUSTER_COLORS.many)
    expect(colorForCount(12)).toBe(CLUSTER_COLORS.many)
  })
})
