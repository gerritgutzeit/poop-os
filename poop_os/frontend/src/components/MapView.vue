<script setup lang="ts">
import { mapsEnabled } from "../maps"
import MapPermission from "./MapPermission.vue"
import { mapLocale } from "../i18n"
import maplibregl from "maplibre-gl"
import type { FeatureCollection, Point } from "geojson"
import { onUnmounted, ref, watch } from "vue"
import { clusterEvents, colorForCount, type GeoPoint } from "../geo/cluster"

const props = defineProps<{
  points: GeoPoint[]
  radius: number
  dark: boolean
}>()

const emit = defineEmits<{ select: [id: string] }>()
const root = ref<HTMLElement | null>(null)
let map: maplibregl.Map | null = null
let viewSignature = ""

const styleUrl = (dark: boolean) =>
  dark ? "https://tiles.openfreemap.org/styles/dark" : "https://tiles.openfreemap.org/styles/liberty"

function collection(): FeatureCollection<Point> {
  const grouped = clusterEvents(props.points, props.radius)
  return {
    type: "FeatureCollection",
    features: grouped.map((cluster) => ({
      type: "Feature",
      geometry: { type: "Point", coordinates: [cluster.longitude, cluster.latitude] },
      properties: {
        id: cluster.id,
        count: cluster.count,
        color: colorForCount(cluster.count),
      },
    })),
  }
}

function addLayers(target: maplibregl.Map) {
  if (target.getSource("spots")) return
  target.addSource("spots", {
    type: "geojson",
    data: collection(),
    cluster: true,
    clusterRadius: 50,
    clusterMaxZoom: 16,
    clusterProperties: {
      events: ["+", ["get", "count"]],
    },
  })
  target.addLayer({
    id: "spot-clusters",
    type: "circle",
    source: "spots",
    filter: ["has", "point_count"],
    paint: {
      "circle-color": ["step", ["get", "events"], "#93b8a5", 2, "#6ee8af", 4, "#00e676", 7, "#00ff98"],
      "circle-radius": ["step", ["get", "events"], 16, 10, 20, 40, 26],
      "circle-stroke-width": 2,
      "circle-stroke-color": "#0e1013",
    },
  })
  target.addLayer({
    id: "spot-cluster-count",
    type: "symbol",
    source: "spots",
    filter: ["has", "point_count"],
    layout: {
      "text-field": ["to-string", ["get", "events"]],
      "text-size": 13,
      "text-font": ["Noto Sans Regular"],
    },
    paint: {
      "text-color": "#0e1013",
      "text-halo-color": "#0e1013",
      "text-halo-width": 0,
    },
  })
  target.addLayer({
    id: "spot-points",
    type: "circle",
    source: "spots",
    filter: ["!", ["has", "point_count"]],
    paint: {
      "circle-color": ["get", "color"],
      "circle-radius": ["case", [">", ["get", "count"], 1], 14, 7],
      "circle-stroke-width": 2,
      "circle-stroke-color": "#0e1013",
    },
  })
  target.addLayer({
    id: "spot-point-count",
    type: "symbol",
    source: "spots",
    filter: ["all", ["!", ["has", "point_count"]], [">", ["get", "count"], 1]],
    layout: {
      "text-field": ["to-string", ["get", "count"]],
      "text-size": 12,
      "text-font": ["Noto Sans Regular"],
    },
    paint: {
      "text-color": "#0e1013",
      "text-halo-color": "#0e1013",
      "text-halo-width": 0,
    },
  })
}

function update() {
  if (!map || !map.getSource("spots")) return
  const data = collection()
  ;(map.getSource("spots") as maplibregl.GeoJSONSource).setData(data)
  const signature = data.features
    .map((feature) => `${feature.properties?.id}:${feature.geometry.coordinates.join(",")}`)
    .sort()
    .join("|")
  if (signature === viewSignature || data.features.length === 0) return
  viewSignature = signature
  const bounds = new maplibregl.LngLatBounds()
  for (const feature of data.features) bounds.extend(feature.geometry.coordinates as [number, number])
  map.fitBounds(bounds, { padding: { top: 160, right: 72, bottom: 100, left: 96 }, maxZoom: 16, duration: 0 })
}

watch(root, () => {
  if (!root.value) return
  map = new maplibregl.Map({
    container: root.value,
    locale: mapLocale(),
    style: styleUrl(props.dark),
    center: [10.45, 51.16],
    zoom: 5,
    attributionControl: { compact: true },
  })
  map.addControl(new maplibregl.NavigationControl({ showCompass: false }), "top-right")
  map.on("load", () => {
    if (!map) return
    addLayers(map)
    update()
  })
  map.on("style.load", () => {
    if (!map) return
    addLayers(map)
    update()
  })
  map.on("click", "spot-clusters", async (event) => {
    const feature = event.features?.[0]
    if (!feature || !map) return
    const source = map.getSource("spots") as maplibregl.GeoJSONSource
    const clusterId = Number(feature.properties?.cluster_id)
    const zoom = await source.getClusterExpansionZoom(clusterId)
    const geometry = feature.geometry as Point
    map.easeTo({ center: geometry.coordinates as [number, number], zoom })
  })
  map.on("click", "spot-points", (event) => {
    const id = event.features?.[0]?.properties?.id
    if (id) emit("select", String(id))
  })
  for (const layer of ["spot-clusters", "spot-points"]) {
    map.on("mouseenter", layer, () => {
      if (map) map.getCanvas().style.cursor = "pointer"
    })
    map.on("mouseleave", layer, () => {
      if (map) map.getCanvas().style.cursor = ""
    })
  }
})

watch(() => [props.points, props.radius], update)
watch(
  () => props.dark,
  (dark) => map?.setStyle(styleUrl(dark)),
)

onUnmounted(() => {
  map?.remove()
  map = null
})
</script>

<template>
  <MapPermission v-if="!mapsEnabled" />
  <div v-else ref="root" class="map-canvas"></div>
</template>
