import type { EventItem } from "../types"

export type GeoPoint = {
  id: string
  latitude: number
  longitude: number
  occurredAt: string
}

export type GeoCluster = {
  id: string
  latitude: number
  longitude: number
  count: number
  lastOccurredAt: string
  events: GeoPoint[]
}

// What the entry dialog shows: a place on the map or a single entry, which may have no place.
export type Selection = Pick<GeoCluster, "id" | "count" | "lastOccurredAt"> & {
  events: { id: string; latitude: number | null; longitude: number | null; occurredAt: string }[]
}

export function locatedPoints(events: EventItem[]): GeoPoint[] {
  return events.flatMap(({ id, latitude, longitude, occurred_at }) =>
    latitude === null || longitude === null ? [] : [{ id, latitude, longitude, occurredAt: occurred_at }],
  )
}

export const CLUSTER_COLORS = {
  single: "#93b8a5",
  few: "#6ee8af",
  some: "#00e676",
  many: "#00ff98",
} as const

export function colorForCount(count: number): string {
  if (count >= 7) return CLUSTER_COLORS.many
  if (count >= 4) return CLUSTER_COLORS.some
  if (count >= 2) return CLUSTER_COLORS.few
  return CLUSTER_COLORS.single
}

const EARTH_RADIUS_M = 6_371_000

export function haversineMeters(lat1: number, lon1: number, lat2: number, lon2: number): number {
  const toRad = (value: number) => (value * Math.PI) / 180
  const dLat = toRad(lat2 - lat1)
  const dLon = toRad(lon2 - lon1)
  const a =
    Math.sin(dLat / 2) ** 2 +
    Math.cos(toRad(lat1)) * Math.cos(toRad(lat2)) * Math.sin(dLon / 2) ** 2
  return 2 * EARTH_RADIUS_M * Math.asin(Math.min(1, Math.sqrt(a)))
}

export function moveNorth(latitude: number, longitude: number, meters: number) {
  return { latitude: latitude + meters / 111_320, longitude }
}

type Working = {
  points: GeoPoint[]
  cellKeys: Set<string>
}

export function clusterEvents(points: GeoPoint[], radiusM: number): GeoCluster[] {
  if (radiusM <= 0) throw new Error("radius must be positive")
  const sorted = [...points].sort((a, b) => a.id.localeCompare(b.id))
  const lat0 = sorted.reduce((sum, point) => sum + point.latitude, 0) / (sorted.length || 1)
  const lon0 = sorted.reduce((sum, point) => sum + point.longitude, 0) / (sorted.length || 1)
  const cos = Math.cos((lat0 * Math.PI) / 180) || 1e-6
  const cellOf = (point: GeoPoint) => {
    const x = (point.longitude - lon0) * cos * 111_320
    const y = (point.latitude - lat0) * 111_320
    return `${Math.floor(x / radiusM)}:${Math.floor(y / radiusM)}`
  }
  const clusters: Working[] = []
  const byCell = new Map<string, Working[]>()

  const index = (cluster: Working, key: string) => {
    if (cluster.cellKeys.has(key)) return
    cluster.cellKeys.add(key)
    const list = byCell.get(key) ?? []
    list.push(cluster)
    byCell.set(key, list)
  }

  for (const point of sorted) {
    const key = cellOf(point)
    const [row, column] = key.split(":").map(Number)
    const candidates: Working[] = []
    const seen = new Set<Working>()
    for (let dRow = -1; dRow <= 1; dRow += 1) {
      for (let dColumn = -1; dColumn <= 1; dColumn += 1) {
        const list = byCell.get(`${row + dRow}:${column + dColumn}`) ?? []
        for (const cluster of list) {
          if (seen.has(cluster)) continue
          seen.add(cluster)
          const fits = cluster.points.every(
            (member) =>
              haversineMeters(member.latitude, member.longitude, point.latitude, point.longitude) <=
              radiusM + 1e-6,
          )
          if (fits) candidates.push(cluster)
        }
      }
    }
    if (candidates.length === 0) {
      const created: Working = { points: [point], cellKeys: new Set() }
      clusters.push(created)
      index(created, key)
      continue
    }
    let best = candidates[0]
    let bestDistance = Number.POSITIVE_INFINITY
    for (const candidate of candidates) {
      const medoid = medoidOf(candidate.points)
      const distance = haversineMeters(medoid.latitude, medoid.longitude, point.latitude, point.longitude)
      if (distance < bestDistance) {
        best = candidate
        bestDistance = distance
      }
    }
    best.points.push(point)
    index(best, key)
  }

  return clusters.map((cluster) => {
    const medoid = medoidOf(cluster.points)
    const last = [...cluster.points].sort((a, b) => b.occurredAt.localeCompare(a.occurredAt))[0]
    return {
      id: medoid.id,
      latitude: medoid.latitude,
      longitude: medoid.longitude,
      count: cluster.points.length,
      lastOccurredAt: last.occurredAt,
      events: [...cluster.points].sort((a, b) => b.occurredAt.localeCompare(a.occurredAt)),
    }
  })
}

function medoidOf(points: GeoPoint[]): GeoPoint {
  let best = points[0]
  let bestSum = Number.POSITIVE_INFINITY
  for (const candidate of points) {
    let sum = 0
    for (const other of points) {
      sum += haversineMeters(candidate.latitude, candidate.longitude, other.latitude, other.longitude)
    }
    if (sum < bestSum || (sum === bestSum && candidate.id < best.id)) {
      best = candidate
      bestSum = sum
    }
  }
  return best
}
